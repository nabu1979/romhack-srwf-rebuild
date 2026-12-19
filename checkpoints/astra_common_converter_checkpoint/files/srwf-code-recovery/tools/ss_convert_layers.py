"""Private diagnostic multi-layer conversion; not game-integrated or title-identified.
Production Mio converter and current Colab remain untouched.
"""
import copy,hashlib,json,math,struct,argparse
from pathlib import Path
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan as layer_plan
from spu_loop_resample import plan_loop,resample_loop,corrected_pitch
from spu_adpcm import encode_loop,encode_oneshot,decode_playback

def sha(d):return hashlib.sha256(d).hexdigest()
def convert_bank(bank,tone,max_bank_bytes):
 bank=copy.deepcopy(bank)
 sample_data=bytearray();samples=[];cache={};quality=[]
 for instrument in bank['instruments']:
  for region in instrument['regions']:
   if not region['valid']:continue
   r=region;key=(r['sample_relative_offset'],r['pcm_bits'],r['pcm_frames'],r['loop_start_frames'],r['loop_mode'])
   if key not in cache:
    off=r['sample_relative_offset'];n=r['pcm_frames'];data=tone[off:off+r['pcm_bytes']]
    if len(data)!=r['pcm_bytes']:raise ValueError('sample out of bounds')
    pcm=[v[0]*256 for v in struct.iter_unpack('b',data)] if r['pcm_bits']==8 else [v[0] for v in struct.iter_unpack('>h',data)]
    if r['loop_mode']=='forward':
     plan=plan_loop(n,r['loop_start_frames'],n,max_bank_bytes)
     target=[round(x) for x in resample_loop(pcm,plan)]
     encoded,enc=encode_loop(target,plan['resampled_loop_start'],len(target),max_bank_bytes)
     decoded=decode_playback(encoded,len(target)+2*plan['resampled_loop_frames']);ls=plan['resampled_loop_start'];ll=plan['resampled_loop_frames']
     if not decoded[ls:ls+ll]==decoded[ls+ll:ls+2*ll]==decoded[ls+2*ll:ls+3*ll]:raise ValueError('loop decoder history mismatch')
     loop_byte=enc['loop_start_block']*16
    elif r['loop_mode']=='off':
     plan=dict(ratio_numerator=1,ratio_denominator=1,original_period_frames=n,resampled_loop_frames=n,resampling_required=False)
     target=pcm;encoded,enc=encode_oneshot(pcm,max_bank_bytes);decoded=decode_playback(encoded,enc['padded_frames']+56);loop_byte=len(encoded)-16
     if any(decoded[enc['padded_frames']:]):raise ValueError('nonzero terminal silence')
    else:raise ValueError('unsupported sample loop type')
    error=[a-b for a,b in zip(target,decoded)];rms=math.sqrt(sum(x*x for x in error)/len(error));peak=max(map(abs,error));idx=len(samples)
    if len(sample_data)+len(encoded)>max_bank_bytes:raise ValueError('aggregate bank exceeds explicit allocation budget')
    info=dict(sample_id=idx,bank_offset=len(sample_data),adpcm_size=len(encoded),loop_relative_byte_offset=loop_byte,source_geometry=list(key),resample_plan=plan,encoding_plan=enc,sha256=sha(encoded),decoded_rmse_vs_resampled_pcm=rms,decoded_peak_error_vs_resampled_pcm=peak,decoder_loop_repeat_verified=r['loop_mode']=='forward')
    cache[key]=idx;samples.append(info);sample_data+=encoded;quality.append(rms)
   r['sample_id']=cache[key]
 return bank,samples,bytes(sample_data)

def convert(raw,record,max_bank_bytes=400000):
 if sha(raw)!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
 if not 0<=record<65:raise ValueError('record')
 t,s,e,end=struct.unpack_from('>4I',raw,record*16);tone=raw[t:s];bank=inspect(tone);count,ptr=struct.unpack_from('>HI',raw,s)
 if count!=1:raise ValueError('single-song bank required')
 base=s+ptr;ppqn,nt,normal,loop=struct.unpack_from('>4H',raw,base)
 if normal!=8+8*nt or not 8<=loop<normal:raise ValueError('sequence header')
 seq=parse_stream(raw,base+normal,e);planned=layer_plan(seq,bank)
 converted,samples,data=convert_bank(bank,tone,max_bank_bytes)
 notes=[]
 for n in planned['notes']:
  r=planned['regions'][n['region_id']];sample=samples[n['sample_id']]
  if sample['source_geometry']!=planned['samples'][n['sample_id']]['source_geometry']:raise ValueError('sample plan mismatch')
  pitch=corrected_pitch(sample['resample_plan'],n['key'],r['unity_key'],r['fine_tune_cents'])
  notes.append(dict(n,spu_pitch_register=pitch['register'],pitch_quantization_error_cents=pitch['error_cents']))
 tempos=[dict(delta_ticks=x,microseconds_per_quarter=y)for x,y in struct.iter_unpack('>II',raw[base+8:base+normal])]
 events=dict(ppqn=ppqn,tempos=tempos,tempo_loop_relative_offset=loop,notes=notes,controls_and_flow=seq['events'],end_tick=seq['end_tick'],loop_start_tick=seq.get('loop_start_tick'),loop_start_offset=seq.get('loop_start_offset'))
 return data,dict(instruments=converted['instruments'],samples=samples),events,planned

def main():
 a=argparse.ArgumentParser();a.add_argument('--record',type=int,required=True);a.add_argument('--out',type=Path,required=True);o=a.parse_args();root=Path(__file__).resolve().parents[1]
 if not o.out.resolve().is_relative_to(root/'private')or o.out.exists():raise ValueError('new private output required')
 raw=(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes();data,ins,events,planned=convert(raw,o.record);o.out.mkdir(parents=True)
 (o.out/'samples.adpcm').write_bytes(data)
 for name,obj in [('instruments.json',ins),('events.json',events),('layer_plan.json',planned)]: (o.out/name).write_text(json.dumps(obj,indent=2)+'\n')
 report={'record':o.record,'title_identity_confirmed':o.record==31,'status':'private diagnostic layer conversion; no game-ready claim','samples':len(ins['samples']),'sample_bytes':len(data),'regions':len(planned['regions']),'notes':len(events['notes']),'native_programs':len(planned['native_programs']),'sample_sha256':sha(data),'limits':['Native per-region table/runtime integration absent.','SPU capacity budget400000 is analysis cap, not reservation.','No new media or user audition.']}
 (o.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
