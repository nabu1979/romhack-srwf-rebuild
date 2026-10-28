#!/usr/bin/env python3
"""Identity-gated private SS->standard-SPU asset trial, NOT game integration.
Outputs original-derived assets only under private/. Keeps unsupported sound
semantics explicit in instrument/event metadata and build fidelity gates.
"""
import argparse,hashlib,json,math,struct
from pathlib import Path
from trial_identity import require_identity
from ss_analysis_tones import inspect,polyphony
from ss_analysis_sequences import parse_stream
from spu_loop_resample import plan_loop,resample_loop,corrected_pitch
from spu_adpcm import encode_loop,encode_oneshot,decode_playback

def sha(d):return hashlib.sha256(d).hexdigest()
def write_json(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('srwf-work'));p.add_argument('--output',type=Path,default=Path('srwf-work/private/converted_mio_trial'));p.add_argument('--max-bank-bytes',type=int,default=400000);a=p.parse_args();root=a.root.resolve();out=a.output.resolve()
 if not out.is_relative_to(root/'private'):raise ValueError('asset output must be under private/')
 raw=(root/'private/inputs/ss-f/files/BGM.BIN').read_bytes();identity=json.loads((root/'manifests/music-trial.json').read_text());record=require_identity(identity,raw)
 if record!=31:raise ValueError('this trial explicitly targets verified archive31 only')
 t,s,e,end=struct.unpack_from('>4I',raw,record*16);tone=raw[t:s];bank=inspect(tone);count,ptr=struct.unpack_from('>HI',raw,s)
 if count!=1:raise ValueError('expected single song bank')
 seqbase=s+ptr;ppqn,nt,normal,loop=struct.unpack_from('>4H',raw,seqbase)
 if normal!=8+8*nt or not 8<=loop<normal:raise ValueError('invalid sequence header')
 tempos=[dict(delta_ticks=x,microseconds_per_quarter=y) for x,y in struct.iter_unpack('>II',raw[seqbase+8:seqbase+normal])]
 seq=parse_stream(raw,seqbase+normal,e)
 if not seq['status'].startswith('validated'):raise ValueError('unsupported sequence')
 pp=polyphony(seq['notes'],bank)
 if pp['unresolved_note_regions']:raise ValueError('unresolved instrument regions')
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
     plan=plan_loop(n,r['loop_start_frames'],n,a.max_bank_bytes)
     target=[round(x) for x in resample_loop(pcm,plan)]
     encoded,enc=encode_loop(target,plan['resampled_loop_start'],len(target),a.max_bank_bytes)
     decoded=decode_playback(encoded,len(target)+2*plan['resampled_loop_frames']);ls=plan['resampled_loop_start'];ll=plan['resampled_loop_frames']
     if not decoded[ls:ls+ll]==decoded[ls+ll:ls+2*ll]==decoded[ls+2*ll:ls+3*ll]:raise ValueError('loop decoder history mismatch')
     loop_byte=enc['loop_start_block']*16
    elif r['loop_mode']=='off':
     plan=dict(ratio_numerator=1,ratio_denominator=1,original_period_frames=n,resampled_loop_frames=n,resampling_required=False)
     target=pcm;encoded,enc=encode_oneshot(pcm,a.max_bank_bytes);decoded=decode_playback(encoded,enc['padded_frames']+56);loop_byte=len(encoded)-16
     if any(decoded[enc['padded_frames']:]):raise ValueError('nonzero terminal silence')
    else:raise ValueError('unsupported sample loop type')
    error=[a-b for a,b in zip(target,decoded)];rms=math.sqrt(sum(x*x for x in error)/len(error));peak=max(map(abs,error));idx=len(samples)
    if len(sample_data)+len(encoded)>a.max_bank_bytes:raise ValueError('aggregate bank exceeds explicit allocation budget')
    info=dict(sample_id=idx,bank_offset=len(sample_data),adpcm_size=len(encoded),loop_relative_byte_offset=loop_byte,source_geometry=list(key),resample_plan=plan,encoding_plan=enc,sha256=sha(encoded),decoded_rmse_vs_resampled_pcm=rms,decoded_peak_error_vs_resampled_pcm=peak,decoder_loop_repeat_verified=r['loop_mode']=='forward')
    cache[key]=idx;samples.append(info);sample_data+=encoded;quality.append(rms)
   r['sample_id']=cache[key]
 notes=[];errors=[]
 for note in seq['notes']:
  regs=[r for r in bank['instruments'][note['program']]['regions'] if r['valid'] and r['key_low']<=note['key']<=r['key_high']]
  if len(regs)!=1:raise ValueError('ambiguous region mapping')
  r=regs[0];sample=samples[r['sample_id']];pitch=corrected_pitch(sample['resample_plan'],note['key'],r['unity_key'],r['fine_tune_cents']);errors.append(abs(pitch['error_cents']))
  notes.append(dict(note,sample_id=r['sample_id'],spu_pitch_register=pitch['register'],pitch_quantization_error_cents=pitch['error_cents']))
 out.mkdir(parents=True,exist_ok=True)
 identity_record=dict(schema=1,trial={k:identity['trial'][k] for k in ['title','user_label','archive_record','sequence_bank_song','identity_verified','source_archive_sha256','identity_evidence']})
 write_json(out/'identity_record.json',identity_record)
 (out/'samples.adpcm').write_bytes(sample_data)
 write_json(out/'instruments.json',dict(instruments=bank['instruments'],samples=samples,spu_bank_size=len(sample_data),spu_base_address=None,allocation_status='relative offsets only; backend must reserve capture/SFX/reverb and validate DMA range',unsupported_or_approximate=['SCSP envelope rates and key scaling retained raw, not translated','SCSP total-level/velocity curves and direct mixer retained, not certified mapping','DSP program hash retained only; no SCSP DSP emulation','LFO/modulation/portamento retained raw; not rendered by codec']))
 write_json(out/'events.json',dict(ppqn=ppqn,tempos=tempos,tempo_loop_relative_offset=loop,notes=notes,controls_and_flow=seq['events'],end_tick=seq['end_tick'],loop_start_tick=seq.get('loop_start_tick'),loop_start_offset=seq.get('loop_start_offset'),note_timing_status='source ticks preserved; backend schedules using tempo segments',controller_status='events preserved; runtime must implement or explicitly reject unsupported controllers'))
 outputs={name:dict(size=(out/name).stat().st_size,sha256=sha((out/name).read_bytes())) for name in ['identity_record.json','samples.adpcm','instruments.json','events.json']}
 manifest=dict(schema=1,status='private_assets_converted_not_game_runtime_verified',title=identity['trial']['title'],archive_record=record,identity_evidence=identity['trial']['identity_evidence'],input_sha256=dict(bgm=sha(raw),tone=sha(tone),sequence_bank=sha(raw[s:e]),dsp=sha(raw[e:end])),identity_record_sha256=sha((out/'identity_record.json').read_bytes()),outputs=outputs,sample_count=len(samples),notes=len(notes),sample_bank_bytes=len(sample_data),analytical_bank_byte_cap=a.max_bank_bytes,bank_cap_status='analysis limit only, NOT an actual SPU reservation',spu_base_address=None,pitch_quantization_max_abs_cents=max(errors),adpcm_decode_rmse_max=max(quality),gate_overlap=pp['peak_gate_overlap_excluding_release_sustain_and_loop_carry'],validation=dict(identity_gate='passed',all_samples_decode='passed',forward_loop_repeat_history='passed',oneshot_terminal_silence='passed',register_root_pitch_range='passed',actual_spu_allocation='not_done',hardware_playback='not_done',original_game_integration='not_done'),fidelity_gates=['Linear resampling interpolation quality and aliasing','ADPCM loss and filter0 loop-entry quality','SPU Gaussian interpolation versus SCSP playback','ADSR/velocity/volume/pan/controller automation','DSP/reverb/LFO/portamento mapping','Release/sustain/loop-boundary voice budget and game SFX coexistence'])
 write_json(out/'build_manifest.json',manifest);print(json.dumps({k:manifest[k] for k in ['status','archive_record','sample_count','notes','sample_bank_bytes','pitch_quantization_max_abs_cents','adpcm_decode_rmse_max','gate_overlap']}))
if __name__=='__main__':main()
