#!/usr/bin/env python3
"""Route A track packer and host ring-buffer playback simulator.

Input is a stereo s16 WAV rendered from the SS original (rendering itself
is out of scope here; no game audio is in this repo) plus intro/loop
frame boundaries.  Output is one .ras blob per track:

    header 64 bytes, then L-channel ADPCM blocks, then R-channel blocks.
    Each channel stream is intro+one loop, block aligned (28 frames).

Loop seam rule: the loop segment is encoded three times in succession
(continuing predictor history) and only the last pass is stored, so the
stored blocks assume the history the loop tail actually produces; the
repeat seam is then the encoder's own periodic solution.  The first
entry (after the intro) decodes the same blocks with intro-end history,
so its first block carries a bounded predictor transient instead.
Measured on a synthetic periodic signal at 32 kHz this gave a seam step
of 763 (source seam 723) versus 2292 for forcing filter 0 at the loop
start; see docs/ROUTE_A_STREAMING_POC.md.  The track's first block uses
filter 0 (no meaningful history exists yet).

Loop boundaries are moved to the next 28-frame block boundary by taking
the intervening frames from the loop start; the effective loop point
shifts by <28 frames (<0.64 ms at 44.1 kHz, <1.27 ms at 22.05 kHz).

Playback model (what the PS1 side must do, simulated here):
each channel voice loops forever over a small SPU-RAM ring
(first block flagged loop-start, last block flagged end+repeat).
The CPU refills the ring slot the playhead just left, copying blocks
from the expanded-RAM cache; the cache source pointer wraps from the
end of the track back to the loop-start block.  Stored blocks carry
flag byte 0; the refill patches flags only on blocks landing at the
ring start/end positions.  simulate() proves the refilled byte stream
decodes to exactly the direct intro+loop*N decode, for any ring size
that is a whole number of refill slots.
"""
import argparse
import json
import struct
import wave
from pathlib import Path

import numpy as np

from spu_adpcm import FILTERS, decode_block, encode_block


def encode_block_fast(pcm, history=(0, 0), filters=range(5)):
    """Vectorised twin of spu_adpcm.encode_block (flags always 0).

    Searches the same (filter, shift) grid with the same tie-breaking
    (lowest error, then lowest filter, then lowest shift) by running all
    candidate predictors in parallel.  The reference implementation is
    pure Python and takes minutes per track; this takes seconds.
    Equivalence is asserted in test_route_a_stream.py.
    """
    combos = [(f, s) for f in filters for s in range(13)]
    a = np.array([FILTERS[f][0] for f, _ in combos], dtype=np.int64)
    b = np.array([FILTERS[f][1] for f, _ in combos], dtype=np.int64)
    step = np.array([1 << (12 - s) for _, s in combos], dtype=np.int64)
    old = np.full(len(combos), history[0], dtype=np.int64)
    older = np.full(len(combos), history[1], dtype=np.int64)
    error = np.zeros(len(combos), dtype=np.int64)
    qs = np.empty((len(pcm), len(combos)), dtype=np.int64)
    for i, target in enumerate(pcm):
        pred = (old * a + older * b + 32) >> 6
        q = np.clip((target - pred + step // 2) // step, -8, 7)
        sample = np.clip(q * step + pred, -32768, 32767)
        error += (target - sample) ** 2
        qs[i] = q & 15
        older, old = old, sample
    best = int(np.argmin(error))  # combos ordered by (filter, shift)
    f, shift = combos[best]
    nibbles = qs[:, best]
    block = bytes([f * 16 + shift, 0] +
                  [int(nibbles[i] | nibbles[i + 1] << 4)
                   for i in range(0, len(pcm), 2)])
    return block, (int(old[best]), int(older[best])), int(error[best])

MAGIC = b"RAS1"
HEADER = struct.Struct("<4sIIIIIIII28x")  # 64 bytes
BLOCK_FRAMES = 28
BLOCK_BYTES = 16


def _align_intro_loop(frames, intro_end, loop_end):
    """Return (intro_blocks, loop_blocks, sample_fn) with block-aligned
    boundaries; frames past loop_end are never used."""
    if not (0 <= intro_end < loop_end <= frames):
        raise ValueError("need 0 <= intro_end < loop_end <= frames")
    intro_blocks = -(-intro_end // BLOCK_FRAMES)
    loop_blocks = -(-(loop_end - intro_end) // BLOCK_FRAMES)
    if loop_blocks == 0:
        raise ValueError("empty loop")
    return intro_blocks, loop_blocks


def encode_channel(pcm, intro_end, loop_end):
    """pcm: list of s16 for one channel. Returns (blocks bytes, meta)."""
    intro_blocks, loop_blocks = _align_intro_loop(len(pcm), intro_end, loop_end)
    loop_len = loop_end - intro_end

    def at(t):
        # t in aligned intro+loop coordinates; wrap inside the loop.
        if t < intro_blocks * BLOCK_FRAMES:
            src = t
            if src >= intro_end:  # alignment tail comes from loop start
                src = intro_end + (src - intro_end) % loop_len
            return pcm[src]
        return pcm[intro_end + (t - intro_blocks * BLOCK_FRAMES) % loop_len]

    total_blocks = intro_blocks + loop_blocks
    history = (0, 0)
    out = bytearray()
    sse = 0
    for i in range(intro_blocks):
        block_pcm = [at(i * BLOCK_FRAMES + j) for j in range(BLOCK_FRAMES)]
        filters = (0,) if i == 0 else range(5)
        block, history, err = encode_block_fast(block_pcm, history, filters)
        out += block
        sse += err
    # Warm-up: encode the loop three times, keep the last pass so the
    # stored blocks assume loop-tail history (see module docstring).
    for _pass in range(3):
        loop_out = bytearray()
        loop_sse = 0
        for i in range(loop_blocks):
            t0 = (intro_blocks + i) * BLOCK_FRAMES
            block_pcm = [at(t0 + j) for j in range(BLOCK_FRAMES)]
            block, history, err = encode_block_fast(block_pcm, history)
            loop_out += block
            loop_sse += err
    out += loop_out
    sse += loop_sse
    meta = dict(intro_blocks=intro_blocks, loop_blocks=loop_blocks,
                total_blocks=total_blocks, sse=sse)
    return bytes(out), meta


def pack_track(left, right, rate, intro_end, loop_end):
    if len(left) != len(right):
        raise ValueError("channel length mismatch")
    lb, lm = encode_channel(left, intro_end, loop_end)
    rb, rm = encode_channel(right, intro_end, loop_end)
    assert lm["total_blocks"] == rm["total_blocks"]
    pitch = round(0x1000 * rate / 44100)
    header = HEADER.pack(MAGIC, rate, pitch, lm["intro_blocks"],
                         lm["loop_blocks"], lm["total_blocks"],
                         intro_end, loop_end, len(lb))
    meta = dict(rate=rate, pitch=pitch, intro_blocks=lm["intro_blocks"],
                loop_blocks=lm["loop_blocks"],
                total_blocks=lm["total_blocks"],
                intro_seconds=lm["intro_blocks"] * BLOCK_FRAMES / rate,
                loop_seconds=lm["loop_blocks"] * BLOCK_FRAMES / rate,
                blob_bytes=len(header) + len(lb) + len(rb),
                rmse_left=(lm["sse"] / (lm["total_blocks"] * BLOCK_FRAMES)) ** .5,
                rmse_right=(rm["sse"] / (rm["total_blocks"] * BLOCK_FRAMES)) ** .5)
    return header + lb + rb, meta


def unpack_track(blob):
    magic, rate, pitch, intro_b, loop_b, total_b, intro_end, loop_end, ch_bytes = \
        HEADER.unpack_from(blob)
    if magic != MAGIC or ch_bytes != total_b * BLOCK_BYTES:
        raise ValueError("bad RAS1 header")
    if len(blob) != HEADER.size + 2 * ch_bytes:
        raise ValueError("blob size mismatch")
    left = blob[HEADER.size:HEADER.size + ch_bytes]
    right = blob[HEADER.size + ch_bytes:]
    return dict(rate=rate, pitch=pitch, intro_blocks=intro_b,
                loop_blocks=loop_b, total_blocks=total_b,
                intro_end=intro_end, loop_end=loop_end,
                left=left, right=right)


def direct_decode(channel_bytes, intro_blocks, total_blocks, repeats):
    """Reference: decode intro + loop*repeats straight from stored blocks."""
    seq = list(range(total_blocks)) + \
        list(range(intro_blocks, total_blocks)) * (repeats - 1)
    history = (0, 0)
    out = []
    for i in seq:
        frames, history = decode_block(
            channel_bytes[i * BLOCK_BYTES:(i + 1) * BLOCK_BYTES], history)
        out += frames
    return out


def simulate_ring(channel_bytes, intro_blocks, total_blocks, repeats,
                  ring_blocks=2048, slot_blocks=512):
    """Simulate SPU ring + CPU refill for one channel.

    Returns (pcm, stats).  The ring is prefilled with the first
    ring_blocks source blocks; each time the playhead finishes a slot,
    that slot is refilled from the cache source pointer, which wraps
    from total_blocks back to intro_blocks.  Flags are patched on the
    blocks at ring positions 0 (loop-start, flag 4) and ring_blocks-1
    (end+repeat, flags 3) at refill time, exactly as the PS1 refill
    must do; the decoder here honours the end+repeat jump.
    """
    if ring_blocks % slot_blocks or slot_blocks == 0:
        raise ValueError("ring must be a whole number of slots")
    target_blocks = total_blocks + (repeats - 1) * (total_blocks - intro_blocks)
    ring = bytearray(ring_blocks * BLOCK_BYTES)
    src = 0          # next cache block to copy into the ring
    copied = 0       # blocks copied so far (for wrap accounting)

    def next_src_block():
        nonlocal src, copied
        i = src
        src += 1
        copied += 1
        if src >= total_blocks:
            src = intro_blocks
        return channel_bytes[i * BLOCK_BYTES:(i + 1) * BLOCK_BYTES]

    def fill_slot(slot):
        base = slot * slot_blocks
        for j in range(slot_blocks):
            pos = base + j
            block = bytearray(next_src_block())
            block[1] = (4 if pos == 0 else 0) | \
                       (3 if pos == ring_blocks - 1 else 0)
            ring[pos * BLOCK_BYTES:(pos + 1) * BLOCK_BYTES] = block

    for slot in range(ring_blocks // slot_blocks):
        fill_slot(slot)

    history = (0, 0)
    out = []
    pos = 0
    played = 0
    refills = 0
    while played < target_blocks:
        block = bytes(ring[pos * BLOCK_BYTES:(pos + 1) * BLOCK_BYTES])
        frames, history = decode_block(block, history)
        out += frames
        played += 1
        pos += 1
        if pos == ring_blocks:
            # end+repeat flag on the last block jumps to ring start
            assert block[1] & 3 == 3
            pos = 0
        if played % slot_blocks == 0 and played < target_blocks:
            # playhead just left slot (played/slot_blocks - 1) mod nslots
            slot = (played // slot_blocks - 1) % (ring_blocks // slot_blocks)
            fill_slot(slot)
            refills += 1
    stats = dict(blocks_played=played, refills=refills,
                 ring_bytes=ring_blocks * BLOCK_BYTES,
                 slot_seconds=None)
    return out, stats


def read_wav_stereo(path):
    with wave.open(str(path), "rb") as w:
        if w.getnchannels() != 2 or w.getsampwidth() != 2:
            raise ValueError("need stereo s16 WAV")
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    vals = struct.unpack("<%dh" % (len(raw) // 2), raw)
    return list(vals[0::2]), list(vals[1::2]), rate


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("wav", type=Path)
    p.add_argument("--intro-end-frame", type=int, required=True)
    p.add_argument("--loop-end-frame", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    left, right, rate = read_wav_stereo(a.wav)
    blob, meta = pack_track(left, right, rate,
                            a.intro_end_frame, a.loop_end_frame)
    a.out.write_bytes(blob)
    print(json.dumps(meta, indent=2))
