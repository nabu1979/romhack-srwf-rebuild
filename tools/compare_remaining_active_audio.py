#!/usr/bin/env python3
"""Recheck remaining mapping candidates using an active PS interval, not title acceptance."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('workspace','recordings','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();private=a.workspace/'srwf-recovery/private';path=private/'effect-diagnostic/compare_audio.py'
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 if sha(path)!='8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c':raise ValueError('comparison revision')
 spec=importlib.util.spec_from_file_location('compare_audio',path);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
 refs={i:private/f'record{i}-candidate-reference/ss-record{i}.wav'for i in (0,1,2,3,24,27,43,46,58,62)}
 audio={i:c.read(path)for i,path in refs.items()};rows=[]
 for no,archive in [(5,0),(6,1),(7,2),(30,24),(35,27),(45,39)]:
  path=a.recordings/f'remaining-native-{no}.private.wav';x=c.read(path);hop=441;n=len(x)//hop
  rms=np.sqrt(np.mean(x[:n*hop].reshape(n,hop,2)**2,axis=(1,2)))
  if max(rms)<=0:raise ValueError('silent input')
  onset=int(np.flatnonzero(rms>max(rms)*.1)[0])*hop;start=onset+44100;ref=x[start:start+8*44100]
  if len(ref)!=8*44100:raise ValueError('insufficient active interval')
  rows.append(dict(sound_test=no,ps_archive=archive,ps_sha256=sha(path),ps_onset_seconds=onset/44100,
                   ps_interval_seconds=[start/44100,(start+len(ref))/44100],comparisons={k:c.compare(ref,v)for k,v in audio.items()}))
 result=dict(status='MAPPING_TRIAGE_ONLY_NOT_ADOPTED_CORRESPONDENCE',source_compare_sha256=sha(private/'effect-diagnostic/compare_audio.py'),
             ss_sha256={i:sha(path)for i,path in refs.items()},rows=rows,
             method='10ms RMS onset above 10% of recording peak RMS; start one second later, compare eight seconds with a global offset only.',
             limits=['No gain correction or time warp; this changes the comparison interval, not audio.',
                     'Only ten preexisting SS candidate renders; different arrangements, keys and tempos may confound rankings.',
                     'This is not evidence for replacing any currently native route.'])
 with a.out.open('x')as f:json.dump(result,f,indent=2);f.write('\n')
if __name__=='__main__':main()
