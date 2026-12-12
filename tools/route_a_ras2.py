#!/usr/bin/env python3
"""Convert a Route A .ras (RAS1, planar) to a RAS2 stream file.

RAS1 layout (payload resident): 64-byte header, all L blocks, all R
blocks.  That cannot head-start from disc: the first seconds need
both channels, which sit megabytes apart in the file.

RAS2 layout (disc file, sector aligned):
  sector 0: 64-byte header (same fields as RAS1 plus slot_blocks,
            file_sectors), rest zero.
  then slot pairs: for each slot of slot_blocks (512) blocks,
            L slot (slot_blocks*16 bytes) then R slot, the final
            slot padded with silence blocks to a whole slot.
  One slot pair is 16KiB = 8 Form-1 sectors at slot_blocks=512, so
  a CD chunk read of one or more slot pairs lands directly in the
  expanded-RAM cache with no deinterleave copy; the player model
  reads blocks out of the interleaved cache (track layout 1).

Conversion is lossless apart from the final-slot silence padding:
deinterleaving a RAS2 reproduces the RAS1 channel bytes exactly.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

MAGIC1 = b"RAS1"
MAGIC2 = b"RAS2"
HEADER1 = struct.Struct("<4sIIIIIIII28x")   # 64 bytes
HEADER2 = struct.Struct("<4sIIIIIIIIII20x")  # 64 bytes
SECTOR = 2048
BLOCK_BYTES = 16


def parse_ras1(blob):
    if len(blob) < 64:
        raise ValueError("short RAS1")
    magic, rate, pitch, intro_b, loop_b, total_b, intro_e, loop_e, ch = \
        HEADER1.unpack_from(blob)
    if magic != MAGIC1 or ch != total_b * BLOCK_BYTES or \
            len(blob) != 64 + 2 * ch or total_b <= intro_b or \
            not 0 < pitch <= 0x3fff:
        raise ValueError("bad RAS1 header")
    return dict(rate=rate, pitch=pitch, intro_blocks=intro_b,
                loop_blocks=loop_b, total_blocks=total_b,
                intro_end=intro_e, loop_end=loop_e, channel_bytes=ch)


def ras1_to_ras2(blob, slot_blocks=512):
    meta = parse_ras1(blob)
    total = meta["total_blocks"]
    ch = meta["channel_bytes"]
    left = blob[64:64 + ch]
    right = blob[64 + ch:64 + 2 * ch]
    nslots = -(-total // slot_blocks)
    slot_bytes = slot_blocks * BLOCK_BYTES
    if (2 * slot_bytes) % SECTOR:
        raise ValueError("slot pair must be a whole number of sectors")
    file_sectors = 1 + nslots * (2 * slot_bytes // SECTOR)
    out = bytearray()
    out += HEADER2.pack(MAGIC2, meta["rate"], meta["pitch"],
                        meta["intro_blocks"], meta["loop_blocks"], total,
                        meta["intro_end"], meta["loop_end"], ch,
                        slot_blocks, file_sectors)
    out += bytes(SECTOR - 64)
    silence = bytes(slot_bytes)
    for s in range(nslots):
        lo = s * slot_bytes
        hi = min(lo + slot_bytes, ch)
        out += left[lo:hi].ljust(slot_bytes, b"\0") if hi > lo else silence
        out += right[lo:hi].ljust(slot_bytes, b"\0") if hi > lo else silence
    assert len(out) == file_sectors * SECTOR
    meta.update(slot_blocks=slot_blocks, slots=nslots,
                file_sectors=file_sectors, file_bytes=len(out),
                seconds=total * 28 / meta["rate"])
    return bytes(out), meta


def ras2_deinterleave(blob):
    """Return (meta, left_bytes, right_bytes) trimmed to channel_bytes."""
    if len(blob) < SECTOR or len(blob) % SECTOR:
        raise ValueError("RAS2 must be sector aligned")
    magic, rate, pitch, intro_b, loop_b, total_b, intro_e, loop_e, ch, \
        slot_blocks, file_sectors = HEADER2.unpack_from(blob)
    if magic != MAGIC2 or file_sectors * SECTOR != len(blob):
        raise ValueError("bad RAS2 header")
    slot_bytes = slot_blocks * BLOCK_BYTES
    nslots = -(-total_b // slot_blocks)
    if file_sectors != 1 + nslots * (2 * slot_bytes // SECTOR):
        raise ValueError("RAS2 geometry")
    left, right = bytearray(), bytearray()
    off = SECTOR
    for _ in range(nslots):
        left += blob[off:off + slot_bytes]
        right += blob[off + slot_bytes:off + 2 * slot_bytes]
        off += 2 * slot_bytes
    meta = dict(rate=rate, pitch=pitch, intro_blocks=intro_b,
                loop_blocks=loop_b, total_blocks=total_b,
                intro_end=intro_e, loop_end=loop_e, channel_bytes=ch,
                slot_blocks=slot_blocks, slots=nslots,
                file_sectors=file_sectors)
    return meta, bytes(left[:ch]), bytes(right[:ch])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ras1", type=Path)
    p.add_argument("ras2", type=Path)
    p.add_argument("--slot-blocks", type=int, default=512)
    a = p.parse_args()
    blob = a.ras1.read_bytes()
    out, meta = ras1_to_ras2(blob, a.slot_blocks)
    # Round-trip check before writing anything.
    meta2, left, right = ras2_deinterleave(out)
    ch = meta["channel_bytes"]
    assert left == blob[64:64 + ch] and right == blob[64 + ch:64 + 2 * ch]
    assert meta2["total_blocks"] == meta["total_blocks"]
    a.ras2.write_bytes(out)
    meta["ras1_sha256"] = hashlib.sha256(blob).hexdigest()
    meta["ras2_sha256"] = hashlib.sha256(out).hexdigest()
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
