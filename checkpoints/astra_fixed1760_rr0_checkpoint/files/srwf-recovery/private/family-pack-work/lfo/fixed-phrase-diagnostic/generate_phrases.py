"""One private record14 three-phrase/22.05kHz diagnostic generator.

Chosen oscillator phase and nominal source score timing are explicit quality
approximations. No source amplitude ADSR, TL, velocity, master, pan, ALFO or DSP
is baked. Native pitch MUST be2048; existing native gain/ADSR remain separate.
No runtime, original asset, media, frozen checkpoint or default is modified.
"""
from __future__ import annotations
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import wave

import numpy as np
import scipy
from scipy.signal import firwin, freqz, resample_poly

P=Path(__file__).resolve().parent;ROOT=P.parents[4]
A=ROOT/'srwf-recovery/private/astra-common-converter'
sys.path[:0]=[str(A),str(A/'lfo'),str(ROOT/'srwf-code-recovery/tools')]
import route_plan
import source_oracle
from common_pipeline import parse_record,reachable,decode_layer,BGM_SHA,DRIVER_SHA
from scsp_loop_boundary import State as WaveState,step
from scsp_lfo import State as LFOState,decode as decode_lfo,sample as sample_lfo
from ss_envelope_plan import source_pitch_register
from ss_reference_envelope import key_scale,worst_release_frames
from spu_adpcm import encode_oneshot,decode_playback,decode_block

POLICY='record14_three_chosen_phase_full_source_tail_half_rate_diagnostic_v1'
MAX_SOURCE_FRAMES=400000
OLD_BANK_BYTES=95088
OLD_BANK_SHA='d6d3a5b984bb2651648a97fd6578b37aedcafcdf82dd3427b2eefe81526820a0'
# Exact old bank SHA is authenticated from canonical compile manifest below;
# no hard-coded source PCM or pitch/control arrays are embedded here.
FILTER_TAPS=257
FILTER_CUTOFF_HZ=9500.0
FILTER_KAISER_BETA=8.6
SPU_SOURCE=ROOT/'srwf-recovery/private/family-pack-work/rr0/private-official-source/spu.cpp'
SPU_SOURCE_SHA='275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d'


def sha(data):return hashlib.sha256(data).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def require(ok,label):
    if not ok:raise ValueError(label)
def integer(x,lo,hi,label):
    require(type(x)is int and lo<=x<=hi,label);return x

def pcm_bytes(pcm):
    a=np.asarray(pcm)
    require(np.all(np.isfinite(a)) and np.all(a==np.rint(a)) and (a.size==0 or (a.min()>=-32768 and a.max()<=32767)),'signed16 PCM overflow/noninteger')
    return a.astype('<i2').tobytes()

def quantize_no_clamp(pcm):
    a=np.asarray(pcm,dtype=np.float64)
    require(a.ndim==1 and len(a)>0 and np.all(np.isfinite(a)),'finite mono waveform required')
    rounded=np.rint(a)
    require(rounded.min()>=-32768 and rounded.max()<=32767,'signed16 filter/reconstruction overflow; no gain normalization or clamp')
    return rounded.astype(np.int16)

def write_wav(path,pcm,rate):
    data=pcm_bytes(pcm)
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(data)

def filter_kernel():
    return firwin(FILTER_TAPS,FILTER_CUTOFF_HZ,window=('kaiser',FILTER_KAISER_BETA),fs=44100,scale=True)

def filter_description(kernel):
    frequency,response=freqz(kernel,worN=131072,fs=44100)
    stop=np.max(np.abs(response[frequency>=11025]));pas=np.abs(response[frequency<=8000])
    require(stop<1e-4 and np.max(abs(pas-1))<1e-3,'anti-alias filter contract')
    return dict(method='scipy.signal.resample_poly with explicit symmetric FIR',taps=len(kernel),
        kernel_f64le_sha256=sha(np.asarray(kernel,dtype='<f8').tobytes()),
        cutoff_hz=FILTER_CUTOFF_HZ,window='Kaiser',kaiser_beta=FILTER_KAISER_BETA,
        source_rate=44100,stored_rate=22050,ratio=[1,2],padtype='constant zero',
        nominal_group_delay_source_samples=(len(kernel)-1)//2,
        implementation_removes_group_delay=True,phase_alignment='output j centered at source frame2j',
        max_stopband_amplitude_at_and_above_11025Hz=float(stop),
        passband_0_to_8000Hz_max_amplitude_error=float(np.max(abs(pas-1))),
        boundary_limit='Zero extension and centered filtering alter start/end; no timing slack or exact transparency claimed')

def downsample(raw,kernel):
    require(0<len(raw)<=MAX_SOURCE_FRAMES,'source extent bound')
    result=resample_poly(np.asarray(raw,dtype=np.float64),1,2,window=kernel,padtype='constant')
    require(len(result)==(len(raw)+1)//2,'half-rate frame count')
    return quantize_no_clamp(result)

def metrics(reference,actual):
    x=np.asarray(reference,dtype=np.float64);y=np.asarray(actual,dtype=np.float64)
    require(x.shape==y.shape and x.size>0,'comparison extent')
    error=y-x;mse=float(np.mean(error*error));power=float(np.mean(x*x))
    return dict(frames=len(x),rms_error=math.sqrt(mse),maximum_absolute_error=float(abs(error).max()),
        snr_db=None if not mse or not power else 10*math.log10(power/mse),
        no_alignment_search=True,no_gain_normalization=True)

def authenticate():
    plan=route_plan.load()
    inputs=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
    raw=(inputs/'BGM.BIN').read_bytes();driver=(inputs/'SDDRVS.TSK').read_bytes()
    require(sha(raw)==BGM_SHA and sha(driver)==DRIVER_SHA,'original source identity')
    source=parse_record(raw,driver,14)
    cached=json.loads((route_plan.CACHE/'shared-plans.json').read_text())
    require(canonical(reachable(source['plans']))==canonical(cached),'original derived plan identity')
    require(len(plan['routes'])==3 and [r['gate_frames_nominal'] for r in plan['routes']]==[195560,100000,107986],'three gate identities')
    region=source['plans']['first']['regions'][13];off=region['region_offset'];rawregion=source['tone'][off:off+32]
    decoded=decode_layer(rawregion)
    require((region['source_program'],region['pcm_bits'],region['loop_mode'],region['sample_relative_offset'],region['pcm_frames'],region['loop_start_frames'],region['unity_key'],region['fine_tune_cents'])==(11,8,'forward',109850,6487,4809,84,0.0),'source region/sample pipeline identity')
    require(not struct.unpack_from('>H',rawregion,2)[0]&0x780 and not struct.unpack_from('>H',rawregion,16)[0],'source FM/shortwave/SBXOR pipeline unsupported')
    require(not decoded['driver_flags']['software_peg_enabled'] and not decoded['driver_flags']['software_plfo_enabled'] and not decoded['driver_flags']['hardware_lfo_modulation_wheel_gate'],'source software/gated pitch side effect')
    require(decoded['hardware_lfo']['amp_depth_code']==0,'amplitude modulation must remain unbaked')
    cfg=decode_lfo(struct.unpack_from('>H',rawregion,20)[0])
    require((cfg.frequency,cfg.pitch_wave,cfg.pitch_depth,cfg.amp_depth,cfg.reset)==(31,1,7,0,False),'reviewed source PLFO identity')
    ins=source['bank']['instruments'][11]
    require(ins['pitchbend_range']==12 and ins['portamento']==0,'source pitch control contract')
    require(worst_release_frames(0,0,decoded['envelope']['release'])==route_plan.TAIL==65474,'source release bound')
    # Use real original guard bytes, never invented interpolation padding.
    start=region['sample_relative_offset'];source_pcm=source['tone'][start:start+region['pcm_frames']+1]
    require(len(source_pcm)==region['pcm_frames']+1,'original interpolation guard absent')
    bank=(route_plan.CACHE/'samples.adpcm').read_bytes();compiled=json.loads((route_plan.CACHE/'compile-report.json').read_text())
    require(len(bank)==OLD_BANK_BYTES and sha(bank)==OLD_BANK_SHA==compiled['files']['samples.adpcm']['sha256'],'unchanged old sample-bank identity')
    return source,driver,region,cfg,source_pcm,plan,bank

def trajectory(source,driver,region,route):
    tempos={tempo for _,tempo in source['tempos']}
    require(len(tempos)==1,'variable source tempo unsupported')
    frames_per_tick=Fraction(next(iter(tempos))*44100,source['ppqn']*1000000)
    count=integer(route['gate_frames_nominal']+route['source_release_bound_frames'],1,MAX_SOURCE_FRAMES,'full source extent')
    controls=route['control_context']['relative_controls']
    changes=[dict(frame=0,bend=route['control_context']['onset_bend'],relative_tick=0)]
    for event in controls:
        require(event['type']=='bend','unreviewed non-bend pitch-window control')
        at=math.ceil(event['tick']*frames_per_tick)
        if at<count:changes.append(dict(frame=at,bend=event['value'],relative_tick=event['tick']))
    require(all(a['frame']<=b['frame'] for a,b in zip(changes,changes[1:])),'source trajectory order')
    pitches=np.empty(count,dtype=np.uint16)
    for i,event in enumerate(changes):
        reg=source_pitch_register(driver,route['key'],region['unity_key'],round(region['fine_tune_cents']*256/100),(event['bend']-64)*4*12)
        require(key_scale(reg,0)==0,'release key scale changes')
        event['source_pitch_register']=reg
        end=changes[i+1]['frame'] if i+1<len(changes) else count
        pitches[event['frame']:end]=reg
    post=[e for e in changes if e['frame']>=route['gate_frames_nominal']]
    require(len(post)==(3 if route['source_event_order']==87 else 6 if route['source_event_order']==731 else 0),'post-KOFF bend trajectory differs')
    return pitches,dict(events=changes,post_gate_events=post,
        timing='ceil(relative nominal source tick*44100*tempo/(PPQN*1e6)); control applies before fetch at that frame',
        source_frames=count,gate_frames=route['gate_frames_nominal'],release_frames=route_plan.TAIL,
        all_source_base_pitch_EG_scales=[0],first_and_steady_context_identical=True)

def render_raw(source_pcm,region,cfg,pitches,*,counter=0,timer=1):
    integer(counter,0,255,'chosen phase counter');integer(timer,1,65535,'chosen phase timer')
    require(0<len(pitches)<=MAX_SOURCE_FRAMES,'bounded trajectory')
    pcm=[v[0]*256 for v in struct.iter_unpack('b',source_pcm)]
    require(len(pcm)>=region['pcm_frames']+1,'source guard geometry')
    state=WaveState();lfo=LFOState(counter,timer);raw=np.empty(len(pitches),dtype=np.int16);trace=[]
    for index,reg in enumerate(pitches):
        lfo,values=sample_lfo(lfo,cfg,int(reg),0)
        nxt,(a,b,fraction,access)=step(state,region['loop_start_frames'],region['pcm_frames'],1,values['source_step_q14'])
        require(access and 0<=a<len(pcm) and 0<=b<len(pcm),'source raw waveform lookup leaves authenticated PCM/guard')
        value=(pcm[a]*(64-fraction)+pcm[b]*fraction)>>6
        require(-32768<=value<=32767 and values['amp_attenuation']==0,'raw amplitude path')
        raw[index]=value
        trace.append((value,nxt.address,nxt.phase,int(nxt.in_loop),int(nxt.reverse),int(access),lfo.counter,lfo.timer))
        state=nxt
    return raw,trace

def gaussian_reconstruct(decoded,source_frames,pitch=2048):
    """Pinned-table scalar SPU Gaussian calculation, no ADSR/gain/whole voice.

    Explicit counter prime=3<<12 and four key-on silent frames match the pinned
    source's KeyOn declarations. This is a waveform diagnostic, not guest timing.
    """
    require(pitch==2048,'half-rate waveform must use pitch2048')
    blob=SPU_SOURCE.read_bytes();require(sha(blob)==SPU_SOURCE_SHA,'approved SPU source identity')
    text=blob.decode();begin=text.index('static constexpr std::array<s16, 0x200> gauss = {{')
    body=text[begin:].split('{{',1)[1].split('}};',1)[0]
    body=re.sub(r'//[^\n]*','',body)
    table=[int(v.strip(),0) for v in body.split(',') if v.strip()]
    require(len(table)==512,'pinned Gaussian table geometry')
    data=np.asarray(decoded,dtype=np.int64);out=np.zeros(source_frames,dtype=np.int64)
    # Source initializes sample_index=3 and loads decoded0..3 as first window.
    for at in range(4,source_frames):
        phase=(at-4)*pitch;index=3+(phase>>12);fraction=(phase>>4)&255
        require(index<len(data),'Gaussian reconstruction exceeds decoded terminal coverage')
        samples=data[index-3:index+1]
        weights=(table[255-fraction],table[511-fraction],table[256+fraction],table[fraction])
        out[at]=sum((int(v)*w)>>14 for v,w in zip(samples,weights))>>1
    return out,dict(source_sha256=SPU_SOURCE_SHA,
        coefficients_function='GenerateInterpolationCoefficients',table_entries=512,
        formula='sum((signed16_sample_i*signed16_weight_i)>>14)>>1',
        source_key_on_silent_frames=4,initial_counter=3<<12,pitch=2048,
        limit='Scalar pinned-table waveform calculation; not full SPU ADSR, decoder timing, IRQ or captured audio')

def generate(output,*,phase_counter=0,phase_timer=1):
    output=Path(output).resolve()
    require(P.resolve() in output.parents and not output.exists(),'fresh output under private diagnostic directory required')
    source,driver,region,cfg,pcm8,plan,oldbank=authenticate()
    integer(phase_counter,0,255,'chosen phase counter');integer(phase_timer,1,65535,'chosen phase timer')
    kernel=filter_kernel();filt=filter_description(kernel)
    output.mkdir(parents=True)
    exe,oracle=source_oracle.build(output/'oracle-private')
    rows=[];encoded_total=0
    for name,route in zip('ABC',plan['routes']):
        pitches,traj=trajectory(source,driver,region,route)
        raw,trace=render_raw(pcm8,region,cfg,pitches,counter=phase_counter,timer=phase_timer)
        check=source_oracle.compare(exe,output/'oracle-private',name,pcm8,pitches,
            region['loop_start_frames'],region['pcm_frames'],phase_counter,phase_timer,trace)
        stored=downsample(raw,kernel)
        encoded,encoding=encode_oneshot([int(v)for v in stored],route['proposed_adpcm_bytes'])
        require(len(encoded)==route['proposed_adpcm_bytes'] and encoding['original_frames']==route['half_rate_frames'],'ADPCM full-tail length differs')
        require(encoded[-16:]==bytes([0,1])+bytes(14) and all(encoded[i+1]==0 for i in range(0,len(encoded)-16,16)),'one-shot terminal/repeat flags')
        decoded=np.asarray(decode_playback(encoded,encoding['padded_frames']+56),dtype=np.int16)
        require(not decoded[encoding['padded_frames']:].any(),'terminal decoder must be zero/no repeat')
        reconstruction=resample_poly(decoded[:len(stored)].astype(np.float64),2,1,window=kernel,padtype='constant')[:len(raw)]
        gaussian,gaussmeta=gaussian_reconstruct(decoded,len(raw))
        base='phrase-'+name
        files={base+'.adpcm':encoded,base+'-source-44100.pcm16le':pcm_bytes(raw),
            base+'-stored-22050.pcm16le':pcm_bytes(stored),base+'-decoded-22050.pcm16le':pcm_bytes(decoded),
            base+'-bandlimited-reconstruction-44100.f64le':np.asarray(reconstruction,dtype='<f8').tobytes(),
            base+'-gaussian-44100.pcm16le':pcm_bytes(gaussian)}
        for filename,data in files.items():(output/filename).write_bytes(data)
        write_wav(output/(base+'-source-44100.wav'),raw,44100)
        write_wav(output/(base+'-stored-22050.wav'),stored,22050)
        write_wav(output/(base+'-decoded-22050.wav'),decoded,22050)
        write_wav(output/(base+'-gaussian-44100.wav'),gaussian,44100)
        for suffix in ('-source-44100.wav','-stored-22050.wav','-decoded-22050.wav','-gaussian-44100.wav'):
            files[base+suffix]=(output/(base+suffix)).read_bytes()
        row=dict(name=name,route=route,trajectory=traj,source_oracle=check,
            source_frames=len(raw),stored_frames=len(stored),native_pitch=2048,
            encoding=encoding,adpcm_bytes=len(encoded),gaussian=gaussmeta,
            native_storage_duration_frames=(encoding['padded_frames']+28)*2,
            terminal_padding_not_a_lifetime_or_VAB_close_witness=True,
            decoded_vs_filtered_half_rate=metrics(stored,decoded[:len(stored)]),
            bandlimited_decoded_reconstruction_vs_source=metrics(raw,reconstruction),
            pinned_gaussian_vs_source=metrics(raw,gaussian),
            files={filename:dict(bytes=len(data),sha256=sha(data)) for filename,data in sorted(files.items())})
        rows.append(row);encoded_total+=len(encoded)
        print(json.dumps(dict(phrase=name,source_frames=len(raw),stored_frames=len(stored),adpcm_bytes=len(encoded),oracle_mismatches=0)),flush=True)
    require(encoded_total==plan['sample_bytes']==171488,'three-phrase sample byte total')
    deps={str(path.relative_to(ROOT)):sha(path.read_bytes()) for path in
        (P/'generate_phrases.py',P/'source_oracle.py',P/'route_plan.py',A/'lfo/scsp_lfo.py',
         ROOT/'srwf-code-recovery/tools/scsp_loop_boundary.py',ROOT/'srwf-code-recovery/tools/spu_adpcm.py',
         ROOT/'srwf-code-recovery/tools/ss_envelope_plan.py')}
    manifest=dict(policy=POLICY,status='PRIVATE_CHOSEN_PHASE_FULL_TAIL_HALF_RATE_WAVEFORM_DIAGNOSTIC_NOT_RUNTIME_OR_AUDIO_ACCEPTANCE',
        record=14,source_rate=44100,stored_rate=22050,native_pitch=2048,
        explicit_phase=dict(counter=phase_counter,timer=phase_timer,policy='each phrase starts from this chosen state; not inferred free-running slot phase'),
        source_sha256=plan['source_sha256'],dependencies_sha256=deps,source_oracle=oracle,
        filter=filt,numpy_version=np.__version__,scipy_version=scipy.__version__,phrases=rows,
        retained_old_bank=dict(bytes=len(oldbank),sha256=sha(oldbank),rewritten=False),
        appended_adpcm_bytes=encoded_total,total_with_old_bank_bytes=len(oldbank)+encoded_total,
        no_baked_amplitude=dict(ADSR=True,TL_velocity_master=True,pan=True,ALFO=True,DSP=True),
        limits=['Three authenticated immutable source trajectories only, including post-KOFF bends; not generic high-rate LFO support',
            'Chosen phase differs from source free-running per-slot phase and prior/idle history',
            'Nominal original source score44100sample timeline; no late KOFF/pause/external control slack or physical clock qualification',
            'Source full-release bound65474 retained; native ADSR/gain must be applied once, separately',
            'Half-rate anti-alias/bandwidth and SPU Gaussian/ADPCM are lossy, no gain normalization or empirical tuning',
            'Old sample bank is retained, not deleted; 266576bytes is not actual route free-space/allocation proof',
            'No runtime/VAB/SFSC/media/default/frozen/original input mutation or whole-F/listening acceptance'])
    manifest['identity_sha256']=sha(canonical(manifest))
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--phase-counter',type=int,default=0);ap.add_argument('--phase-timer',type=int,default=1)
    args=ap.parse_args();m=generate(args.output,phase_counter=args.phase_counter,phase_timer=args.phase_timer)
    print(json.dumps(dict(identity_sha256=m['identity_sha256'],total_with_old_bank_bytes=m['total_with_old_bank_bytes'],native_pitch=m['native_pitch'])))
