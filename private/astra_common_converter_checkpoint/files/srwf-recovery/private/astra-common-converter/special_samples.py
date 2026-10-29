"""Explicit local candidates for source zero-LEA and pingpong sample geometry.
Never silently used by common_pipeline or a production build.
"""
import copy,math,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P),str(P/'pingpong')]
from common_pipeline import *
from pingpong_candidate import expand
from ss_reference_envelope import release_bound_frames

class SpecialSamples:
    def __init__(self,raw,driver,record,*,pingpong_scale=8):
        self.source=parse_record(raw,driver,record)
        self.driver=driver;self.record=record;self.scale=pingpong_scale
        self.report=dict(record=record,status='EXPLICIT_SAMPLE_CANDIDATE_NOT_AUDIO_ACCEPTED')
        if record not in (8,61):raise ValueError('only independently investigated records supported')
    def convert(self,bank,tone,budget):
        if tone!=self.source['tone']or bank!=self.source['bank']:raise ValueError('source binding')
        modified=copy.deepcopy(bank); special=[]
        for ins in modified['instruments']:
            for r in ins['regions']:
                if not r['valid']:continue
                if self.record==8 and r['loop_mode']=='forward'and r['pcm_frames']==r['loop_start_frames']==0:
                    if (r['region_offset'],r['sample_relative_offset'],r['pcm_bits'])!=(698,178320,8):raise ValueError('zeroLEA binding')
                    original=copy.deepcopy(r);extent=len(tone)-r['sample_relative_offset']
                    if extent!=11520:raise ValueError('finite source extent')
                    r.update(loop_mode='off',pcm_frames=extent,pcm_bytes=extent)
                    special.append((r['region_offset'],original))
                elif self.record==61 and r['loop_mode']=='pingpong':
                    if (r['sample_relative_offset'],r['pcm_frames'],r['loop_start_frames'],r['pcm_bits'])!=(13194,16329,0,8):raise ValueError('pingpong binding')
                    special.append((r['region_offset'],copy.deepcopy(r)));r['loop_mode']='off'
        converted,samples,temporary=convert_bank(modified,tone,budget)
        original_by_offset={off:r for off,r in special};sample_ids={}
        for ins in converted['instruments']:
            for r in ins['regions']:
                if r['region_offset']in original_by_offset:
                    sid=r['sample_id'];original=original_by_offset[r['region_offset']]
                    r.clear();r.update(copy.deepcopy(original),sample_id=sid);sample_ids[sid]=original
        chunks=[temporary[s['bank_offset']:s['bank_offset']+s['adpcm_size']]for s in samples]
        for sid,r in sample_ids.items():
            s=samples[sid];s['source_geometry']=[r[k]for k in ('sample_relative_offset','pcm_bits','pcm_frames','loop_start_frames','loop_mode')]
            if self.record==61:
                pcm=[v[0]*256 for v in struct.iter_unpack('b',tone[r['sample_relative_offset']:r['sample_relative_offset']+r['pcm_frames']+1])]
                if len(pcm)!=r['pcm_frames']+1:raise ValueError('guard missing')
                data,info,target,decoded=expand(pcm,max_bytes=budget,scale=self.scale)
                chunks[sid]=data
                err=[a-b for a,b in zip(target,decoded)]
                s.update(adpcm_size=len(data),loop_relative_byte_offset=0,resample_plan=info['resample_plan'],encoding_plan=info['encoding_plan'],sha256=sha(data),
                         decoded_rmse_vs_resampled_pcm=math.sqrt(sum(x*x for x in err)/len(err)),decoded_peak_error_vs_resampled_pcm=max(map(abs,err)),decoder_loop_repeat_verified=True,
                         explicit_variant='guard_and_reverse_1_over_64_pingpong_expansion',expansion_scale=self.scale)
            else:
                s['explicit_variant']='finite_source_container_zero_LEA_snapshot'
                s['resample_plan']['source_loop_geometry_was_zero']=True
                self.report.update(source_extent_frames=11520,source_pitch_register=0x7000,source_step_q14=4096,
                    source_release_bound_frames=release_bound_frames(decode_layer(tone[698:730])['envelope'],0x7000),
                    observed_120s_gate_max_frames=10716,observed_source_span_bound_bytes=6774,
                    proof_source='record8-reference/target-gates.json',
                    condition='fixed score/note/controller geometry; finite source observation spans 6 notes only; target release/sample-end safety is a separate runtime verification')
        result=bytearray()
        for s,data in zip(samples,chunks):s['bank_offset']=len(result);result+=data
        if len(result)>budget:raise ValueError('aggregate bank budget')
        self.report.update(bank_bytes=len(result),sample_sha256=sha(result),sample_ids=sorted(sample_ids))
        return converted,samples,bytes(result)
    def transform(self,plans,samples,adpcm,tone,driver):
        overrides={};used=[]
        for p in phases(plans):
            for n in p['notes']:
                r=p['regions'][n['region_id']]
                if n['sample_id']not in self.report['sample_ids']:continue
                used.append(n)
                if self.record==8 and (n['key']!=60 or r['unity_key']!=84):raise ValueError('unreviewed zeroLEA note')
                pitch=source_pitch_register(driver,n['key'],r['unity_key'],round(r['fine_tune_cents']*256/100),0)
                step=((0x400^(pitch&1023))<<(((pitch>>11)&15)^8))>>4
                plan=samples[n['sample_id']]['resample_plan'];value=round(step/4*plan['ratio_numerator']/plan['ratio_denominator'])
                if not 1<=value<=16383:raise ValueError('derived pitch range')
                overrides[n['region_id'],n['key']]=value
        channels={n['channel']for n in used}
        for p in phases(plans):
            for e in p['controls_and_flow']:
                if e.get('channel')in channels and (e['type']=='bend'or e['type']=='controller'and e['controller']==1 and e['value']&64):
                    raise ValueError('special sample candidate requires no bend or LFO-enable command on used channel')
        self.report.update(notes=len(used),pitch_overrides=[dict(region=rid,key=key,register=pitch)for(rid,key),pitch in sorted(overrides.items())],
                           no_bend_or_CC1_ON_on_used_channels=True,
                           limits=['Not actual PS Gaussian/voice/audio acceptance.','No generic sound RAM snapshot or unknown bytes substituted.','No source default changed.'])
        return plans,samples,adpcm,overrides,self.report
