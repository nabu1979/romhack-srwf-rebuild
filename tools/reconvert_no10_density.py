#!/usr/bin/env python3
"""Fresh No.10 sample-density diagnostics; no gain or EQ changes."""
import argparse, copy, hashlib, json, math, struct, sys
from fractions import Fraction
from pathlib import Path
from probe_spu_sample_density import scaled_plan
from spu_loop_resample import resample_loop
from spu_adpcm import encode_loop, decode_playback

def main():
    if not __debug__:raise RuntimeError('Inherited conversion checks require Python without -O')
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('workspace','baseline','metadata','out'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--sample',type=int,choices=(5,8,14),default=14)
    a=p.parse_args();root=a.workspace.resolve();out=a.out.resolve()
    if out.exists() or not out.is_relative_to(root):
        raise ValueError('fresh output inside private restored workspace required')
    common=root/'srwf-recovery/private/astra-common-converter'
    sys.path[:0]=[str(common),*[str(common/n)for n in ('velocity','envelope','effects','high_pitch')]]
    from common_pipeline import build_record,convert_bank
    from velocity import driver_v220_velocity
    from common_envelope import native_timing_plan
    from effects import prove_disabled_inputs
    sha=lambda b:hashlib.sha256(b).hexdigest()
    inp=root/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
    raw=(inp/'BGM.BIN').read_bytes();driver=(inp/'SDDRVS.TSK').read_bytes()
    if sha(raw)!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131' or sha(driver)!='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8':
        raise ValueError('original identity mismatch')
    audit={}
    def transform(plans,samples,blob,tone,driver):
        sid=a.sample; samples=copy.deepcopy(samples);sample=samples[sid];old=dict(sample)
        region=plans['first']['regions'][sid]
        expected_unity,expected_depth,program={5:(72,0,1),8:(62,0,4),14:(84,4,9)}[sid]
        sample_budget=80000 if sid==5 else 40000
        if region['sample_id']!=sid or region['unity_key']!=expected_unity or region['fine_tune_cents']!=0 or region['pitch_lfo_depth']!=expected_depth:
            raise ValueError('sample tuning/LFO identity')
        if plans['first']['instrument_parameters'][program]['pitchbend_range']!=12:
            raise ValueError('bend range identity')
        notes=[n for phase in (plans['first'],plans['loop']) if phase for n in phase['notes'] if n['sample_id']==sid]
        if any(n['region_id']!=sid for n in notes):raise ValueError('shared sample has other region')
        keys=sorted({n['key']for n in notes})
        if sid==5:
            if min(keys)<57 or max(keys)>59 or region['modulation_flags']!=0:
                raise ValueError('unreviewed sample5 note/modulation range')
            plan=scaled_plan(sample['resample_plan'],4,sample_budget)
            allowance=12
            bound_basis='full +/-12 semitone bend bound; PLFO depth0 and modulation_flags0'
        elif sid==14:
            if min(keys)<60 or max(keys)>79:raise ValueError('unreviewed note range')
            plan=scaled_plan(sample['resample_plan'],2,40000)
            allowance=14
            bound_basis='runtime +/-12 semitone bend and conservative +/-2 semitone LFO allowance'
        else:
            if min(keys)<55 or max(keys)>79 or region['modulation_flags']!=0:
                raise ValueError('unreviewed note/modulation range')
            # Ch5 is never bent. Ch13 uses this sample only in the intro,
            # before its first bend; no ch13 sample8 note exists in the loop.
            for phase_index,phase in enumerate((plans['first'],plans['loop'])):
                for channel in {n['channel'] for n in phase['notes'] if n['sample_id']==8}:
                    active=[n for n in phase['notes'] if n['sample_id']==8 and n['channel']==channel]
                    end=max(n['tick']+n['duration'] for n in active)
                    bends=[c for c in phase['controls_and_flow'] if c['type']=='bend' and c['channel']==channel]
                    if channel==5:
                        if bends:raise ValueError('ch5 bend invalidates density proof')
                    elif channel==13 and phase_index==0:
                        if any(c['tick']<=end for c in bends):raise ValueError('intro bend overlaps sample8')
                    else:raise ValueError('unreviewed sample8 channel lifetime')
            plan=dict(sample['resample_plan'])
            period=plan['original_period_frames'];length=((period*7+70)//140)*28
            ratio=Fraction(length,period);entry=((plan['original_loop_start']*ratio.numerator+28*ratio.denominator-1)//(28*ratio.denominator))*28
            plan.update(ratio_numerator=ratio.numerator,ratio_denominator=ratio.denominator,
                        resampled_loop_start=entry,resampled_loop_frames=length,total_frames=entry+length,
                        adpcm_bytes=(entry+length)//28*16,pitch_compensation_ratio=float(ratio),resampling_required=True)
            allowance=0
            bound_basis='ch5 never bends; ch13 sample8 ends before any bend and is absent in loop; PLFO depth0'
        hi=4096*2**((max(keys)+allowance-expected_unity)/12)*plan['pitch_compensation_ratio']
        lo=4096*2**((min(keys)-allowance-expected_unity)/12)*plan['pitch_compensation_ratio']
        if not 1<=lo<=hi<16383:raise ValueError('pitch headroom failed')
        off,bits,n,loop,mode=sample['source_geometry']
        if bits!=8 or mode!='forward':raise ValueError('source geometry')
        pcm=[v[0]*256 for v in struct.iter_unpack('b',tone[off:off+n])]
        target=[round(x)for x in resample_loop(pcm,plan)]
        encoded,enc=encode_loop(target,plan['resampled_loop_start'],len(target),sample_budget)
        start,length=plan['resampled_loop_start'],plan['resampled_loop_frames']
        decoded=decode_playback(encoded,start+3*length)
        if decoded[start:start+length]!=decoded[start+length:start+2*length] or decoded[start:start+length]!=decoded[start+2*length:]:
            raise ValueError('loop decoder history mismatch')
        error=[x-y for x,y in zip(target,decoded)]
        sample.update(resample_plan=plan,encoding_plan=enc,adpcm_size=len(encoded),
                      loop_relative_byte_offset=enc['loop_start_block']*16,sha256=sha(encoded),
                      decoded_rmse_vs_resampled_pcm=math.sqrt(sum(x*x for x in error)/len(error)),
                      decoded_peak_error_vs_resampled_pcm=max(map(abs,error)),decoder_loop_repeat_verified=True)
        result=bytearray()
        for i,s in enumerate(samples):
            data=encoded if i==sid else blob[s['bank_offset']:s['bank_offset']+s['adpcm_size']]
            if sha(data)!=s['sha256']:raise ValueError('sample identity mismatch')
            s['bank_offset']=len(result);result+=data
        if len(result)>400000:raise ValueError('bank budget exceeded')
        audit.update(sample=sid,density_ratio=plan['pitch_compensation_ratio'],keys=keys,old_sample_bytes=old['adpcm_size'],new_sample_bytes=len(encoded),
                     old_bank_bytes=len(blob),new_bank_bytes=len(result),conservative_pitch_bounds=[lo,hi],
                     pitch_bound_assumption=bound_basis)
        return plans,samples,bytes(result),{},audit
    build_record(raw,driver,5,out,prune=True,velocity=driver_v220_velocity,envelope=native_timing_plan,
                 allow_extended_lfo=True,eliminate_disabled_lfo=True,prove_disabled_effect_inputs=prove_disabled_inputs,
                 sample_converter=convert_bank,post_sample_transform=transform,progress=lambda s:print(s,flush=True))
    oldmeta=a.metadata.read_bytes();meta=bytearray(oldmeta)
    sid=a.sample; original_plan=json.loads((a.baseline/'instruments.json').read_text())['samples'][sid]['resample_plan'];original_ratio=(original_plan['ratio_numerator'],original_plan['ratio_denominator'])
    if len(meta)!=19*16 or struct.unpack_from('<2I',meta,sid*16)!=original_ratio:
        raise ValueError('baseline runtime ratio mismatch')
    new_plan=json.loads((out/'instruments.json').read_text())['samples'][sid]['resample_plan']
    struct.pack_into('<2I',meta,sid*16,new_plan['ratio_numerator'],new_plan['ratio_denominator']);(out/'metadata.bin').write_bytes(meta)
    for name in ('profile.c','first.groups','steady.groups','native-mapping.json'):
        if (out/name).read_bytes()!=(a.baseline/name).read_bytes():raise ValueError('unexpected non-pitch change: '+name)
    names=('first.sfsc','first.groups','steady.sfsc','steady.groups','metadata.bin','staged.vh','samples.adpcm')
    manifest=dict(status='ISOLATED_SAMPLE_DENSITY_DIAGNOSTIC',record=5,audit=audit,
                  files={n:dict(sha256=sha((out/n).read_bytes()),bytes=(out/n).stat().st_size)for n in names},
                  baseline_sha256={n:sha(oldmeta if n=='metadata.bin' else (a.baseline/n).read_bytes())for n in names},
                  limits=['Not a new mapping or volume/EQ adjustment.','Runtime recording and mixed-audio comparison required before acceptance.'])
    (out/'asset-variant.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':main()
