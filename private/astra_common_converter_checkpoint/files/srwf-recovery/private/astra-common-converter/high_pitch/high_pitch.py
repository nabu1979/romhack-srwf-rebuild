"""Opt-in high-key-only SCSP-output pre-render candidate; not a production default.
No source assets embedded.  Envelope/gain/DSP are deliberately not baked in.
"""
from pathlib import Path
import hashlib, math, struct, sys
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from scsp_loop_boundary import State,step
from ss_analysis_tones import inspect
from ss_control_analysis import decode_layer
from ss_envelope_plan import source_pitch_register
from spu_adpcm import encode_oneshot,decode_playback
BGM_SHA='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
DRIVER_SHA='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
TONE_SHA='596ec09d3f6ed0939ecff8a4d8a3e25009a815ac1fa31d7ecabc33458a2295ca'
def sha(b):return hashlib.sha256(b).hexdigest()

def render_oneshot_pcm(pcm_with_guard, frame_count, source_pitch, max_frames=441000):
    """Exact pinned-core pre-envelope PCM for no-FM/no-shortwave constant pitch.

    The SCSP's six-bit interpolation truncation and integer output arithmetic
    intentionally retain the source's high-pitch aliasing.  This is not an
    anti-aliased resampling policy or a claim about PS Gaussian interpolation.
    """
    if not 0<frame_count<=65535 or len(pcm_with_guard)<frame_count+1:
        raise ValueError('explicit source guard and 16-bit nonzero LEA required')
    if any(type(x)is not int or not -32768<=x<=32767 for x in pcm_with_guard):
        raise ValueError('signed16 PCM required')
    if not 0<=source_pitch<32768:raise ValueError('pitch/shortwave register')
    increment=((0x400^(source_pitch&0x7ff))<<(((source_pitch>>11)&15)^8))>>4
    if increment==0:raise ValueError('nonprogressing source pitch')
    state=State();out=[];trace=[]
    for _ in range(max_frames+1):
        nxt,(a,b,frac,access)=step(state,0,frame_count,0,increment)
        value=0
        if access:
            if max(a,b)>=len(pcm_with_guard):raise ValueError('source lookup leaves provided RAM span')
            value=(pcm_with_guard[a]*(64-frac)+pcm_with_guard[b]*frac)>>6
            out.append(value)
        trace.append(dict(sample=value,address0=a,address1=b,fraction=frac,access=access,
                          address=nxt.address,phase=nxt.phase,in_loop=nxt.in_loop,reverse=nxt.reverse))
        state=nxt
        if not access:return out,trace
    raise ValueError('bounded one-shot render exceeded max_frames')

def make_record7_candidate(raw,driver,max_adpcm_bytes=400000):
    """Return (adpcm_bytes, metadata, source_output_pcm), changing no input data.

    Consumer must add a separate key100-only sample/region override. Source keys
    other than100 keep their old sample/pitch. Runtime adoption is not selected.
    """
    if sha(raw)!=BGM_SHA or sha(driver)!=DRIVER_SHA:raise ValueError('source revision')
    t,s,_,_=struct.unpack_from('>4I',raw,7*16)
    return make_record7_tone_candidate(raw[t:s],driver,max_adpcm_bytes)

def make_record7_tone_candidate(tone,driver,max_adpcm_bytes=400000):
    if sha(tone)!=TONE_SHA or sha(driver)!=DRIVER_SHA:raise ValueError('record7 tone/driver revision')
    bank=inspect(tone)
    region=bank['instruments'][10]['regions'][0];r=region
    if (r['region_offset'],r['sample_relative_offset'],r['pcm_frames'],r['pcm_bits'],r['unity_key'],r['fine_tune_cents'],r['loop_start_frames'],r['loop_mode'])!=(544,151832,7359,8,72,0.0,0,'off'):
        raise ValueError('record7 region identity')
    rawregion=tone[r['region_offset']:r['region_offset']+32];d=decode_layer(rawregion)
    if d['hardware_lfo']['pitch_depth_code']or d['hardware_lfo']['amp_depth_code']or d['driver_flags']['software_peg_enabled']or d['driver_flags']['software_plfo_enabled']:
        raise ValueError('candidate requires no source modulation')
    if struct.unpack_from('>H',rawregion,2)[0]&0x780 or struct.unpack_from('>H',rawregion,16)[0]:
        raise ValueError('candidate requires normal PCM/no SBXOR/no FM')
    offset=r['sample_relative_offset'];frames=r['pcm_frames'];source=tone[offset:offset+frames+1]
    if len(source)!=frames+1:raise ValueError('actual source guard missing')
    pcm=[x[0]*256 for x in struct.iter_unpack('b',source)]
    pitch=source_pitch_register(driver,100,r['unity_key'],round(r['fine_tune_cents']*256/100),0)
    output,trace=render_oneshot_pcm(pcm,frames,pitch)
    adpcm,encoding=encode_oneshot(output,max_adpcm_bytes)
    decoded=decode_playback(adpcm,encoding['padded_frames']+56)
    errors=[a-b for a,b in zip(output,decoded)];mse=sum(x*x for x in errors)/len(output)
    power=sum(x*x for x in output)/len(output)
    metadata=dict(status='candidate_not_selected_for_runtime',record=7,source_program=10,source_region_id=13,source_sample_id=13,only_source_key=100,source_pitch_register=pitch,target_spu_pitch_register=4096,
      source_frames=frames,source_pcm_bits=8,source_geometry=[offset,8,frames,0,'off'],rendered_frames=len(output),source_increment_q14=((0x400^(pitch&0x7ff))<<(((pitch>>11)&15)^8))>>4,
      source_guard_present=True,guard_used=any(x['access']and max(x['address0'],x['address1'])>=frames for x in trace),maximum_lookup=max(x['address1']for x in trace if x['access']),source_stop_output_frame=len(output),
      adpcm_size=len(adpcm),loop_relative_byte_offset=len(adpcm)-16,encoding_plan=encoding,adpcm_sha256=sha(adpcm),pre_adpcm_pcm_sha256=sha(struct.pack('<'+'h'*len(output),*output)),
      adpcm_pre_interpolation_error=dict(rmse=math.sqrt(mse),peak=max(map(abs,errors)),snr_db=None if not mse else 10*math.log10(power/mse)),
      decoded_padding_max_absolute=max(map(abs,decoded[len(output):encoding['padded_frames']]),default=0),
      waveform_only=True,source_eg_pitch_must_stay=pitch,other_keys_unchanged_by_this_function=True,
      limits=['No source/target EG, gain, DSP or PS Gaussian interpolation is included.','Fixed key100, zero bend and no modulation only; reusing at another pitch is not exact source playback.','Source waveform before ADPCM is exact for the validated pinned-core path; PS output remains a lossy candidate.','Consumer must preserve all other source keys and sample definitions; no existing converter, profile or runtime was changed.'])
    return adpcm,metadata,output
