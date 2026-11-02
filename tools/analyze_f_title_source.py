#!/usr/bin/env python3
"""Summarize private SS cold-boot queue/PCM evidence without publishing assets."""
import argparse, hashlib, json, re, struct
from pathlib import Path
import numpy as np
from scipy.io import wavfile


def sha(b): return hashlib.sha256(b).hexdigest()


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('capture','ss-exe','decoded-wav','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();exe=a.ss_exe.read_bytes();ram=(a.capture/'high-at-pcm.bin').read_bytes()
 if sha(exe)!='a7e9a648641d728dcf6f60a778d6a1e5ccfebc77c92a0d3fd64cbcd5f19db409':raise ValueError('SS executable identity')
 windows=[(0x6018d68,0x6018dda),(0x600a434,0x600a4d0),(0x6089fe4,0x608a184)]
 for s,e in windows:
  if ram[s-0x6000000:e-0x6000000]!=exe[s-0x6004000:e-0x6004000]:raise ValueError('resident code differs')
 log=(a.capture/'core.log').read_text();commands=[]
 for m in re.finditer(r'SRWF_CMD frame=(\d+) addr=([0-9a-f]+) size=(\d+) bytes=([0-9a-f]{32})',log):
  b=bytes.fromhex(m[4]);op=b[0]
  if op in (1,2,0x85,0x86):commands.append(dict(frame=int(m[1]),opcode=hex(op),control=b[2],bank=b[3] if op==1 else None))
 if [x['frame'] for x in commands if x['opcode']=='0x85']!=[1266]:raise ValueError('recorded cold-boot PCM start differs')
 raw=(a.capture/'pcm-writes.bin').read_bytes();rows=list(struct.iter_unpack('<4I',raw));groups=[]
 for row in rows:
  if row[2]!=4 or not 0x7c000<=row[1]<0x80000:raise ValueError('unexpected PCM write')
  if not groups or row[1]!=groups[-1][-1][1]-4:groups.append([])
  groups[-1].append(row)
 pcm=b''.join(row[3].to_bytes(4,'big') for g in groups for row in reversed(g))
 actual=np.frombuffer(pcm,dtype='>i2').astype(float);rate,decoded=wavfile.read(a.decoded_wav)
 if rate!=18900 or decoded.ndim!=1 or len(actual)<130944:raise ValueError('PCM geometry')
 x,y=actual[:130944],decoded[:130944].astype(float);error=float(np.mean((x-y)**2))
 result=dict(schema='f-title-source-runtime-v1',source_game='SS F',emulator='Yabause libretro 8926b0c6c347f8c5c755911ddb0ac695420ffbf8 + read-only trace',bios='HLE',input='cold boot, no controller input, fresh backup RAM',
  frames=1710,reported_fps=60,reported_output_rate=44100,game_pcm_rate=18900,
  resident_code_windows_equal=[dict(start=hex(s),end=hex(e)) for s,e in windows],
  commands=commands,title_start_bgm_record=49,pcm_cue='0x7f00',
  decoded_vs_driver=dict(frames=130944,correlation=float(np.corrcoef(x,y)[0,1]),
   snr_db=float(10*np.log10(np.mean(x*x)/error)),max_absolute_error=float(max(abs(x-y))),
   driver_pcm_sha256=sha(actual[:130944].astype('<i2').tobytes()),reference_pcm_sha256=sha(decoded[:130944].tobytes())),
  input_sha256={n:sha((a.capture/n).read_bytes()) for n in ('core.log','trace.log','pcm-writes.bin','high-at-pcm.bin')},
  limits=['Finite HLE emulator trace, not Saturn hardware acceptance.',
   'Recorded frame window assumes the same cold boot and fresh backup RAM.',
   'Source driver XA decoding differs slightly from FFmpeg; correlation is not exact equality.',
   'SS PCM source is identified by script, source index and driver output; no extra BGM record assigned.'])
 if result['decoded_vs_driver']['correlation']<.999:raise ValueError('source PCM correspondence failed')
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['decoded_vs_driver']))

if __name__=='__main__':main()
