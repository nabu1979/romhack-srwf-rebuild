#!/usr/bin/env python3
"""Generate a self-authored synthetic SSF constant fixture or compare its output.
No original game bytes. Outputs private to keep engineering artifacts together.
"""
import argparse,pathlib,struct,zlib,json
import numpy as np
from ss_reference_envelope import curve

def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('--compare',action='store_true');a=p.parse_args();r=a.root
 if 'private' not in r.parts:raise ValueError('private outputs only')
 if not a.compare:
  ram=bytearray(0x2100);struct.pack_into('>II',ram,0,0x70000,0x1000);ram[0x1000:0x1002]=b'\x60\xfe';ram[0x2000:0x2100]=b'\x40\x00'*128
  blob=zlib.compress(struct.pack('<I',0)+ram);(r/'synthetic_constant.ssf').write_bytes(b'PSF\x11'+struct.pack('<III',0,len(blob),zlib.crc32(blob))+blob);return
 x=np.fromfile(r/'synthetic_envelope.pcm',dtype='<i2').reshape(-1,2)[:,0];env=dict(attack=16,hold=False,decay1=0,decay2=6,release=18,decay_level=0,key_rate_scale=0,loop_start_link=False)
 _,gain=curve(env,0x68c1,len(x),4410);prediction=np.floor(16384*gain)*27/32
 error=float(np.sqrt(np.mean((x[:3000]-prediction[:3000])**2)))
 report=dict(status='SINGLE_SYNTHETIC_NATIVE_REFERENCE_NOT_HARDWARE',sample_pcm=16384,pitch=0x68c1,eg=env,attack_rmse_pcm=error,latency_adjustment_samples=0,observed_peak=int(x.max()),peak_sample=int(x.argmax()),scope='First3000samples only; buffered keyoff excluded; native27/32 output scaling included')
 (r/'synthetic_envelope_model_check.json').write_text(json.dumps(report,indent=2)+'\n')
 if error>=1:raise AssertionError('representative curve differs by >=1 PCM RMS')
if __name__=='__main__':main()
