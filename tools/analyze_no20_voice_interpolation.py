#!/usr/bin/env python3
"""Finite No.20 vocal sample test: encoding/interpolation, excluding gain/EG/DSP.

This is an isolated signal model, not a recording or a complete SCSP/SPU emulator.
It cannot identify the subjective vocal/backing balance of the mixed game audio.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
import numpy as np
from scipy.signal import welch
from spu_adpcm import decode_playback


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('bgm','instruments','adpcm','gaussian','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    sha=lambda b:hashlib.sha256(b).hexdigest()
    raw=a.bgm.read_bytes()
    if sha(raw)!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':
        raise ValueError('source identity')
    sample=json.loads(a.instruments.read_text())['samples'][22]
    offset,bits,frames,loop,mode=sample['source_geometry']
    if (offset,bits,frames,loop,mode)!=(170486,8,15743,0,'off'):
        raise ValueError('source vocal geometry')
    tone,end=struct.unpack_from('>2I',raw,16*16)
    if tone+offset+frames>end:raise ValueError('source extent')
    pcm=np.frombuffer(raw,dtype='i1',offset=tone+offset,count=frames).astype(np.int64)*256
    blob=a.adpcm.read_bytes();encoded=blob[sample['bank_offset']:sample['bank_offset']+sample['adpcm_size']]
    if sha(encoded)!=sample['sha256']:raise ValueError('ADPCM identity')
    decoded=np.array(decode_playback(encoded,frames+56),dtype=np.int64)
    g=np.array(json.loads(a.gaussian.read_text()),dtype=np.int64)
    if g.shape!=(512,) or np.any(abs(g)>32768):raise ValueError('Gaussian table')
    pitch=2048  # observed native voice; source key72, unity84, ratio1
    pos=np.arange((frames+32)*2,dtype=np.int64)*pitch;i=pos>>12;f=(pos>>4)&255
    def at(x,k):
        return np.where((k>=0)&(k<len(x)),x[np.clip(k,0,len(x)-1)],0)
    def linear(x):
        return (at(x,i)*(4096-(pos&4095))+at(x,i+1)*(pos&4095))/4096.
    def gaussian(x):
        terms=[at(x,i-3)*g[255-f],at(x,i-2)*g[511-f],at(x,i-1)*g[256+f],at(x,i)*g[f]]
        return (sum(t>>14 for t in terms)>>1).astype(float)
    signals={'source_pcm_linear':linear(pcm),'adpcm_linear':linear(decoded),'adpcm_gaussian':gaussian(decoded)}
    bands=[(0,200),(200,1000),(1000,3000),(3000,8000),(8000,16000)]
    def measure(x):
        hz,power=welch(x,44100,nperseg=4096)
        return dict(rms=float(np.sqrt(np.mean(x*x))),peak=float(max(abs(x))),
                    energy=[float(power[(hz>=lo)&(hz<hi)].sum())for lo,hi in bands])
    rows={name:measure(x)for name,x in signals.items()};ref=rows['source_pcm_linear']
    for row in rows.values():
        row['rms_db_vs_source_linear']=20*math.log10(row['rms']/ref['rms'])
        row['bands_db_vs_source_linear']=[10*math.log10(x/y)if x>0 and y>0 else None for x,y in zip(row['energy'],ref['energy'])]
    result=dict(status='ISOLATED_FINITE_SAMPLE_MODEL_NOT_MIXED_VOCAL_BALANCE',record=16,sample=22,source_frames=frames,native_pitch=pitch,
                input_sha256={k:sha(getattr(a,k).read_bytes())for k in ('bgm','instruments','adpcm','gaussian')},bands_hz=bands,rows=rows,
                limits=['Zero extension, no artificial loop, whole one-shot plus terminal samples; no fitted gain.',
                        'Excludes envelope, TL, master gain, reverb and overlapping instruments.',
                        'Linear source interpolation and four-tap integer Gaussian model are not complete chip emulation.'])
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v['rms_db_vs_source_linear']for k,v in rows.items()}))

if __name__=='__main__':main()
