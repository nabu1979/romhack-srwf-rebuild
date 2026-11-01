#!/usr/bin/env python3
"""Private original-driver counterfactual: zero one source PCM range at a time.

This locates influential sample ranges, including their DSP/mixing effects.
It is not linear stem separation and does not modify distributed assets.
"""
import argparse,hashlib,json,struct,subprocess,math
from pathlib import Path
import numpy as np
from scipy.io import wavfile

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dir','instruments','harness','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--record',type=int,default=5)
    p.add_argument('--reference-name',default='ss-record5.wav')
    p.add_argument('--samples',type=int,nargs='+')
    a=p.parse_args();src=a.reference_dir.resolve();out=a.out.resolve()
    if out.exists() or 'private' not in out.parts:raise ValueError('fresh private output required')
    image=src/'initial_batches.ssf';plan=(src/'positive-plan.bin').read_bytes()
    if plan[:8]!=b'SRHP'+struct.pack('<I',1):raise ValueError('plan revision')
    contract=json.loads((src/'contract.json').read_text())
    if contract['bgm_sha256']!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131' or contract['archive_record']!=a.record:
        raise ValueError('source record identity')
    count=struct.unpack_from('<I',plan,8)[0];tone=next(x for x in contract['copies']if x['name']=='tone_bank0')
    samples=json.loads(a.instruments.read_text())['samples'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if a.samples is not None:
        requested=set(a.samples)
        if not requested <= {s['sample_id'] for s in samples}:raise ValueError('unknown sample ID')
        samples=[s for s in samples if s['sample_id'] in requested]
    out.mkdir(parents=True)
    def render(label,new):
        pp=out/(label+'.plan.bin');wav=out/(label+'.wav');pp.write_bytes(new)
        subprocess.run([str(a.harness),str(image),str(pp),str(wav),str(out/(label+'.harness.json')),'10'],check=True,capture_output=True)
        rate,x=wavfile.read(wav)
        if rate!=44100 or x.shape!=(441000,2) or x.dtype!=np.int16:raise ValueError('PCM geometry')
        return x.astype(float),sha(wav),sha(pp)
    full,full_sha,_=render('control',plan)
    rate,original=wavfile.read(src/a.reference_name)
    if rate!=44100 or not np.array_equal(full,original[:len(full)]):raise ValueError('control differs from existing reference')
    bands=[(0,200),(200,1000),(1000,3000),(3000,8000),(8000,16000)]
    def energy(x):
        f=np.fft.rfftfreq(len(x),1/44100);z=np.fft.rfft(x*np.hanning(len(x))[:,None],axis=0)
        return [float(np.sum(abs(z[(f>=lo)&(f<hi)])**2))for lo,hi in bands]
    ref=energy(full);rows=[]
    for sample in samples:
        sid=sample['sample_id'];offset,bits,n,loop,mode=sample['source_geometry'];length=n*bits//8
        if offset<0 or offset+length>tone['bytes']:raise ValueError('sample range outside original bank')
        write=struct.pack('<3I',1,tone['address']+offset,length)+bytes(length)
        modified=plan[:8]+struct.pack('<I',count+1)+write+plan[12:]
        actual,wav_sha,plan_sha=render('without-sample'+str(sid),modified)
        rem,difference=energy(actual),energy(full-actual)
        row=dict(sample=sid,zeroed_bytes=length,plan_sha256=plan_sha,wav_sha256=wav_sha,
                 bands=[dict(hz=list(b),remaining_db=10*math.log10(r/f) if r>0 else None,
                             difference_energy_over_full=d/f)for b,f,r,d in zip(bands,ref,rem,difference)])
        rows.append(row);print(sid,round(row['bands'][-1]['difference_energy_over_full'],5),flush=True)
    result=dict(status='ORIGINAL_DRIVER_PCM_RANGE_COUNTERFACTUAL_NOT_LINEAR_STEMS',
                inputs={name:sha(path)for name,path in [('image',image),('plan',src/'positive-plan.bin'),('reference',src/a.reference_name),('instruments',a.instruments),('harness',a.harness)]},
                record=a.record,control_sha256=full_sha,control_exact_reference_prefix=True,seconds=10,rows=rows,
                limits=['Source note events, timing, tone settings and DSP code remain unchanged; one PCM range is replaced with signed zero.',
                        'Difference includes downstream DSP/mixing interactions, not an independently additive instrument stem.',
                        'A source contribution does not itself prove PS note loss or the cause of spectral attenuation.'])
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
