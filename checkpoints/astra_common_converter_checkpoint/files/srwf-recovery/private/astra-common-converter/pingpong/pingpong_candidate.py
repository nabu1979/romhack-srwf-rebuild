"""Opt-in pingpong PCM expansion with source 1/64 reverse/guard semantics.
Not native PS Gaussian equivalence, accepted quality, or a production default.
Only LSA=0 PCM8/16 no-FM geometry with explicit LEA guard is supported here.
"""
from pathlib import Path
import copy,hashlib,json,math,struct,sys
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path[:0]=[str(P.parent),str(ROOT/'srwf-code-recovery/tools')]
from common_pipeline import parse_record,phases,sha
from scsp_loop_boundary import State,step
from spu_loop_resample import plan_loop
from spu_adpcm import encode_loop,decode_playback
from ss_envelope_plan import source_pitch_register

def source_value(pcm_with_guard,position):
    """Exact 6-bit source value at unfolded position (constant positive step).
    Reverse is complementary frac63-f, NOT naively reversed PCM.
    """
    end=len(pcm_with_guard)-1
    if end<=0:raise ValueError('nonempty waveform plus guard required')
    a=position.numerator//position.denominator if hasattr(position,'numerator')else math.floor(position)
    fraction=math.floor((position-a)*64)
    a%=2*end
    if a>=end:a,fraction=2*end-1-a,63-fraction
    return (int(pcm_with_guard[a])*(64-fraction)+int(pcm_with_guard[a+1])*fraction)>>6

def expand(pcm_with_guard,max_bytes=400000,scale=1):
    from fractions import Fraction
    end=len(pcm_with_guard)-1
    plan=plan_loop(2*end,0,2*end,max_bytes)
    if scale!=1:
        period=max(28,((2*end*scale+14)//28)*28)
        ratio=Fraction(period,2*end)
        plan.update(ratio_numerator=ratio.numerator,ratio_denominator=ratio.denominator,resampled_loop_frames=period,total_frames=period,adpcm_bytes=period//28*16,pitch_compensation_ratio=float(ratio),resampling_required=True)
    ratio=Fraction(plan['ratio_numerator'],plan['ratio_denominator'])
    pcm=[source_value(pcm_with_guard,Fraction(i,1)/ratio)for i in range(plan['total_frames'])]
    adpcm,encoding=encode_loop(pcm,0,len(pcm),max_bytes)
    decoded=decode_playback(adpcm,len(pcm)*3)
    assert decoded[:len(pcm)]==decoded[len(pcm):2*len(pcm)]==decoded[2*len(pcm):]
    return adpcm,dict(resample_plan=plan,encoding_plan=encoding,expanded_frames=len(pcm),
                     adpcm_size=len(adpcm),decoder_loop_repeat_verified=True,
                     source_waveform_interpretation='unfolded pingpong; reverse fraction63-f; actual LEA guard'),pcm,decoded[:len(pcm)]

def render_source(pcm,increment,frames):
    state=State();out=[]
    for i in range(frames):
        state,(a,b,f,access)=step(state,0,len(pcm)-1,3,increment)
        assert access
        out.append((int(pcm[a])*(64-f)+int(pcm[b])*f)>>6)
    return np.asarray(out,dtype=float)

def metric(ref,test):
    err=test-ref;rms=float(np.sqrt(np.mean(err*err)));power=float(np.mean(ref*ref))
    return dict(rmse=rms,peak=float(np.max(np.abs(err))),snr_db=None if rms==0 else 10*math.log10(power/(rms*rms)))

def main():
    from fractions import Fraction
    raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    src=parse_record(raw,driver,61);regs=src['plans']['first']['regions'];r=regs[1]
    assert (r['loop_mode'],r['loop_start_frames'],r['pcm_bits'])==('pingpong',0,8)
    data=src['tone'][r['sample_relative_offset']:r['sample_relative_offset']+r['pcm_frames']+1]
    if len(data)!=r['pcm_frames']+1:raise ValueError('actual guard unavailable')
    pcm=[v[0]*256 for v in struct.iter_unpack('b',data)]
    adpcm,info,target,decoded=expand(pcm)
    pairs=sorted({(n['region_id'],n['key'])for p in phases(src['plans'])for n in p['notes']if regs[n['region_id']]['loop_mode']=='pingpong'})
    metrics=[];formula_checks=0
    for rid,key in pairs:
        region=regs[rid];pitch=source_pitch_register(driver,key,region['unity_key'],0,0)
        octave=((pitch>>11)&15)^8;increment=((0x400^(pitch&1023))<<octave)>>4
        frames=math.ceil(2*(len(pcm)-1)*16384/increment)+20
        reference=render_source(pcm,increment,frames)
        # Direct unfolded formula must exactly match independently validated
        # source state machine at every used phase, including both turns.
        formula=np.asarray([source_value(pcm,Fraction(i*increment,16384))for i in range(frames)])
        assert np.array_equal(reference,formula);formula_checks+=frames
        plan=info['resample_plan'];ideal=increment/4*plan['ratio_numerator']/plan['ratio_denominator'];spu=round(ideal)
        if not 1<=spu<=16383:raise ValueError('pitch range')
        positions=np.arange(frames)*spu/4096
        coords=np.arange(len(target)+1);targetwrap=np.asarray(target+[target[0]],dtype=float);decodedwrap=np.asarray(decoded+[decoded[0]],dtype=float)
        # Same explicit linear target model used by prior sample diagnostics;
        # real SPU Gaussian interpolation and EG remain outside this result.
        out=np.interp(positions%len(target),coords,decodedwrap)
        uncompressed=np.interp(positions%len(target),coords,targetwrap)
        metrics.append(dict(region=rid,key=key,source_pitch=pitch,source_step_q14=increment,spu_pitch=spu,
                            pitch_error_cents=1200*math.log2(spu/ideal),frames=frames,
                            before_adpcm_linear_model=metric(reference,uncompressed),after_adpcm_linear_model=metric(reference,out),
                            first_44100_frames_actual_pitch=metric(reference[:44100],out[:44100]),
                            matched_phase_quantization_removed=metric(np.asarray([source_value(pcm,Fraction(i*spu*plan['ratio_denominator'],4096*plan['ratio_numerator']))for i in range(frames)],dtype=float),out)))
    (P/'candidate.adpcm').write_bytes(adpcm)
    report=dict(record=61,status='OPT_IN_SAMPLE_CANDIDATE_NOT_AUDIO_ACCEPTED',sample_id=1,used_region_keys=len(pairs),
                source_formula_vs_boundary_model_exact_samples=formula_checks,adpcm_sha256=sha(adpcm),**info,
                metrics=metrics,limits=['No native PS Gaussian or full source DSP/EG output comparison.',
                 'Forward expansion is approximate after finite-rate sampling, target pitch quantization, ADPCM and interpolation.',
                 'No default converter or media changed.','Source gated LFO has no CC1 ON anywhere and is proven disabled separately.'])
    (P/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ('record','status','source_formula_vs_boundary_model_exact_samples','adpcm_size','used_region_keys')}))
if __name__=='__main__':main()
