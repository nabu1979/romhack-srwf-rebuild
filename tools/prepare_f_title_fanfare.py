#!/usr/bin/env python3
"""Extract SS title XA cue 0x7f00 and prepare a private one-voice PS archive68.

The original XA and generated PCM/VAB/SEQ never belong in Git. Runtime evidence
identifies the source; this builder does not claim Android/listening acceptance.
"""
import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from ps1_analysis_compare import extents
from ps1_analysis_seq import parse
from spu_adpcm import encode_oneshot, decode_playback

TSR_SHA = '1552088421cc77141356bc79710031c8d6469bfb1c25a7b3977723050fd57994'
XA_SHA = '2b3f0d1ecdf2685fa7868a8cea8258f16da8d82a00b80ecc6a2096206189475e'
PS68_SHA = '95b2d26c25013c957de4a943a94cc12f1efbd09ac05a03d45aa899b848d17367'


def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok, message):
    if not ok: raise ValueError(message)


def vlq(n):
    out = [n & 127]
    while n >> 7:
        n >>= 7
        out.append((n & 127) | 128)
    return bytes(reversed(out))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('ss-raw', 'tsr-unpacked', 'ps-bgm', 'out'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args()
    need('private' in a.out.resolve().parts and not a.out.exists(), 'fresh private output')
    tsr = a.tsr_unpacked.read_bytes()
    need(sha(tsr) == TSR_SHA, 'TSR identity')
    # VM opcode22: first argument * 128 + second argument - 1.
    need(tsr[0x8eb2:0x8eb5] == bytes([0x22, 0xfe, 1]), 'title PCM request')
    index = 0x14363
    off = int.from_bytes(tsr[index+254*3:index+254*3+3], 'big')
    entry = tsr[index+off:index+off+6]
    sector, units = int.from_bytes(entry[:3], 'big'), int.from_bytes(entry[3:], 'big')
    need((off, sector, units) == (0xd7ca, 142379, 1023), 'title XA index')
    # Last clip of ADPCM.XA. Its ISO size is in 2048-byte logical sectors;
    # actual audio sectors are Mode2/Form2, with 2304 bytes of XA sound groups.
    lba, count = 101750 + sector, 37
    with a.ss_raw.open('rb') as f:
        f.seek(lba*2352)
        xa = f.read(count*2352)
    need(sha(xa) == XA_SHA, 'exact source XA sectors')
    for i in range(count):
        sec = xa[i*2352:(i+1)*2352]
        need(sec[15] == 2 and sec[16:20] == sec[20:24]
             and sec[16:18] == bytes(2) and sec[18] in (0x64, 0xe4) and sec[19] == 0x44, 'XA format/subheader')
    a.out.mkdir(parents=True)
    (a.out/'source.xa').write_bytes(xa)
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'psxstr', '-i', str(a.out/'source.xa'),
                    '-c:a', 'pcm_s16le', str(a.out/'source.wav')], check=True)
    rate, pcm = wavfile.read(a.out/'source.wav')
    need(rate == 18900 and pcm.ndim == 1 and len(pcm) == 149184, 'decoded geometry')
    frames = units*128  # Exact source host stop threshold; padded tail is not music.
    pcm = pcm[:frames]
    converted = resample_poly(pcm.astype(np.float64), 7, 6)
    need(np.max(np.abs(converted)) <= 32767, 'resampling must not clip')
    converted = np.rint(converted).astype(np.int16)
    adpcm, encoding = encode_oneshot(converted.astype(int).tolist(), 104512)
    decoded = np.array(decode_playback(adpcm, len(converted)), dtype=np.float64)
    error = np.mean((decoded-converted)**2)
    snr = 10*np.log10(np.mean(converted.astype(float)**2)/error)
    wavfile.write(a.out/'resampled.wav', 22050, converted)
    wavfile.write(a.out/'spu-decoded.wav', 22050, decoded.astype(np.int16))
    raw = a.ps_bgm.read_bytes()
    start, end = extents(raw, 'paired')[1][68]
    old = raw[start:end]
    need(sha(old) == PS68_SHA, 'PS archive68 identity')
    vh_off, vb_relative = struct.unpack_from('<II', old)
    vb_off = vb_relative + 4
    seq_size, vh_size, vb_size = vh_off-8, vb_off-vh_off, len(old)-vb_off
    need((seq_size, vh_size, vb_size) == (1528, 6176, 104512), 'original extent')
    # Retain the original outer extent and seven-program table allocation.
    # Only program0/tone0/sample1 is reachable. Natural SPU END retires playback.
    vh = bytearray(old[vh_off:vb_off])
    struct.pack_into('<HH', vh, 20, 1, 1)  # used tone and sample counts
    vh[32:] = bytes(vh_size-32)
    vh[32:48] = old[vh_off+32:vh_off+48]
    tone = bytearray(32)
    tone[:8] = bytes([0, 0, 127, 64, 72, 0, 0, 127])
    # Immediate attack, full sustain, no reverb, no vibrato/portamento.
    struct.pack_into('<HHHH', tone, 16, 0x00ff, 0x1fc0, 0, 1)
    vh[2080:2112] = tone
    # Trailing zero padding belongs to sample1, after its terminating END block.
    struct.pack_into('<H', vh, vh_size-512+2, vb_size//8)
    seq = (b'pQES\0\0\0\1' + struct.pack('>H', 480) + (500000).to_bytes(3, 'big')
           + bytes([4, 2]) + bytes([0, 0xc0, 0, 0, 0xb0, 7, 127,
                                    0, 0xb0, 10, 64, 0, 0x90, 60, 127])
           + vlq(7200) + bytes([0x80, 60, 0])  # 7.5 s, after natural sample end
           + vlq(4320) + bytes([0xff, 0x2f]))  # retain original 12 s SEQ end
    parsed = parse(seq)
    need(parsed['events'][-1]['tick'] == 11520, 'one-shot SEQ termination')
    result = old[:8] + seq.ljust(seq_size, b'\0') + bytes(vh) + adpcm.ljust(vb_size, b'\0')
    need(len(result) == len(old), 'fixed archive extent')
    (a.out/'archive68.bin').write_bytes(result)
    report = dict(schema='f-title-fanfare-asset-v1', source=dict(kind='SS_ADPCM_XA',
        cue='0x7f00', tsr_request_offset='0x8eb2', index_offset=hex(index),
        group=254, item=0, sector_in_file=sector, absolute_lba=lba, sectors=count,
        stop_units=units, stop_frames=frames, sample_rate=rate,
        tsr_sha256=sha(tsr), xa_sha256=sha(xa), decoded_pcm_sha256=sha(pcm.tobytes())),
        target=dict(ps_archive=68, logical_cue=78, runtime='original_PS_SEQ_VAB_one_voice',
        sample_rate=22050, center_key=72, note_key=60, expected_spu_pitch=2048,
        reverb=False, gain=1.0, active_adpcm_bytes=len(adpcm), reserved_sample_bytes=vb_size,
        archive_bytes=len(result), archive_sha256=sha(result), original_archive_sha256=sha(old),
        seq_seconds=12, resampled_pcm_sha256=sha(converted.tobytes())),
        encoding=encoding, spu_codec_snr_db=float(snr),
        ffmpeg_version=subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0],
        limits=['Native one-shot sample path; not an extra SS BGM record.',
                'SCSP/native gain, SPU interpolation and Android listening require evaluation.',
                'Other 56 custom BGM routes are unchanged.'])
    (a.out/'asset.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__': main()
