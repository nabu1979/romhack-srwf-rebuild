#!/usr/bin/env python3
"""Verify private same-profile full/dry diagnostics and compute PCM metrics."""
import argparse,json,pathlib,hashlib,wave
import numpy as np

def compare(root, full='reference60', dry='dry60_v2'):
    a=json.loads((root/(full+'.json')).read_text()); b=json.loads((root/(dry+'.json')).read_text())
    assert a['preroll_frames']==b['preroll_frames'], 'timing mismatch'
    x=dict(a['before_start_reads16']);y=dict(b['before_start_reads16'])
    expected={0x100016+32*i for i in range(6)}
    changed={k for k,v in x.items() if y.get(k)!=v}
    assert changed==expected, ('unexpected prestart register differences',changed)
    for k in expected:assert y[k]==(x[k]&~0xe0), 'non-EFSDL mutation'
    assert b['mute_violation_observations']==0, 'return level reenabled'
    def pcm(name):
        with wave.open(str(root/(name+'.wav'))) as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(2,2,44100)
            return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64)
    p,q=pcm(full),pcm(dry);assert p.shape==q.shape
    return dict(register_differences_before_start=[[hex(k),x[k],y[k]] for k in sorted(changed)],
        mute_violation_observations=0,check_interval_output_frames=441,
        full_rms=float(np.sqrt(np.mean(p*p))),dry_rms=float(np.sqrt(np.mean(q*q))),
        difference_rms=float(np.sqrt(np.mean((p-q)**2))),correlation=float(np.corrcoef(p,q)[0,1]),
        full_sha256=hashlib.sha256((root/(full+'.wav')).read_bytes()).hexdigest(),
        dry_sha256=hashlib.sha256((root/(dry+'.wav')).read_bytes()).hexdigest(),
        limits='Isolated sound driver; sampled 10-ms register checks, not instruction-level proof; no PS1 claim.')
def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--full',default='reference60');p.add_argument('--dry',default='dry60_v2');a=p.parse_args()
    if 'private' not in a.root.parts or 'private' not in a.output.parts:raise ValueError('private paths only')
    a.output.write_text(json.dumps(compare(a.root,a.full,a.dry),indent=2)+'\n')
if __name__=='__main__':main()
