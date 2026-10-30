"""Actual C source-clock replay plus explicitly synthetic ENDX capacity scenarios."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,subprocess,sys
from collections import defaultdict
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P));import build_converter as bc
D=bc.ROOT/'srwf-code-recovery/driver'
class Region(C.Structure):_fields_=[('program',C.c_uint8),('sample',C.c_uint8)]
class Silent(C.Structure):_fields_=[('before',C.c_uint32),('tick',C.c_uint32),('duration',C.c_uint32),('channel',C.c_uint8),('key',C.c_uint8)]
class Segment(C.Structure):_fields_=[('duration',C.c_uint32),('tempo',C.c_uint32)]
def trace(folder,src,profile,loops):
 lib=C.CDLL(str(P/'trace_clock.so'));replay=lib.replay
 replay.restype=C.c_int
 # Pointer/int defaults are explicit: ctypes must not truncate host addresses.
 ptr=C.c_void_p;u=C.c_uint32
 replay.argtypes=[ptr,u,ptr,u,ptr,u,ptr,u,ptr,u,u,u,ptr,u,ptr,u,ptr,u,u,u,u,u,ptr,u,ptr]
 data={name:(C.c_uint8*len(b)).from_buffer_copy(b)for name in ['first.sfsc','steady.sfsc','first.groups','steady.groups']for b in [(folder/name).read_bytes()]}
 regions=(Region*len(profile['regions']))(*(Region(r['program'],r['sample'])for r in profile['regions']))
 sil={phase:json.loads((folder/f'{phase}-silent.json').read_text())for phase in ('first','steady')}
 silent={phase:(Silent*len(rows))(*(Silent(r['before_event_index'],r['tick'],r['duration'],r['channel'],r['key'])for r in rows))for phase,rows in sil.items()}
 segs=(Segment*len(src['tempos']))(*(Segment(*r)for r in src['tempos']));rows=(u*(100000*12))();stats=(u*4)()
 args=[]
 for name in ['first.sfsc','steady.sfsc','first.groups','steady.groups']:args.extend([data[name],len(data[name])])
 r=replay(*args,regions,len(regions),len(src['bank']['instruments']),profile['sample_count'],silent['first']if len(silent['first'])else None,len(silent['first']),silent['steady']if len(silent['steady'])else None,len(silent['steady']),segs,len(segs),src['ppqn'],src['tempo_loop_index'],256,loops,rows,100000,stats)
 assert r==0,('actual C replay failed',r)
 return [tuple(rows[i*12:(i+1)*12])for i in range(stats[0])],dict(events=stats[0],source_steps=stats[1],max_source_group_gates=stats[2],completed_note_loops=stats[3])
def peak(intervals):
 events=[]
 for start,end in intervals:
  events.extend([(start,1),(end,-1)])
 events.sort(key=lambda row:(row[0],row[1]));cur=best=0
 for _,delta in events:cur+=delta;best=max(best,cur)
 return best

def synthetic_capacity(rows,certs,steps,onset_delay,gate_delay,service_delay,endx_extra):
 # 88 samples/source step is an explicit ideal scenario, NEVER a runtime premise.
 notes={r[2]:r for r in rows if r[0]==1};offs={}
 for r in rows:
  if r[0]==2:offs.setdefault(r[2],r[1]*88+gate_delay)
 rr_intervals=[];held_intervals=[];all_intervals=[];missing=0
 horizon=steps*88+200000
 for note,r in notes.items():
  start=r[1]*88+onset_delay;gate=offs.get(note,horizon);rid=r[6]
  if rid in certs:
   cert=certs[rid];length=(cert['decoded_frames']*4096+cert['target_pitch']-1)//cert['target_pitch']
   terminal=horizon if endx_extra is None else start+length+8+endx_extra
   end=max(gate,terminal)+service_delay;rr_intervals.append((start,end))
   if gate<end:held_intervals.append((max(gate,start),end))
  else:end=gate
  all_intervals.append((start,max(start,end)))
  if note not in offs:missing+=1
 return dict(ideal_samples_per_source_step=88,onset_delivery_delay_samples=onset_delay,gate_delivery_delay_samples=gate_delay,service_delay_samples=service_delay,endx_extra_delay_samples=endx_extra,max_retained_rr0=peak(rr_intervals),max_rr0_after_musical_gate=peak(held_intervals),max_all_note_leases_ignoring_nonrr_release_tails=peak(all_intervals),boundary_note_offs_not_observed=missing,native_allocator_capacity_proved=False)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--generated',type=Path,default=P/'generated');args=ap.parse_args();out=args.generated.resolve()
 src,plans,samples,adpcm,old,pair,vh,header,changes,roundtrips,cache=bc.prepare()
 cert=json.loads((out/'owned-natural-certificate.json').read_text());assert cert['capability']==bc.CAPABILITY and cert['schema']=='srwf-rr0-original-owned-natural-v1'
 assert cert['certificate_digest']==bc.digest({k:v for k,v in cert.items()if k!='certificate_digest'})
 assert not cert['physical_timing_accepted']and not cert['audio_accepted'];assert cert['original_plans_sha256']==bc.digest(plans)
 for phase in ('first','steady'):
  assert(out/f'{phase}.sfsc').read_bytes()==pair[phase];assert(out/f'{phase}.groups').read_bytes()==pair[phase+'_groups']
 assert(out/'profile.c').read_bytes()==(cache/'profile.c').read_bytes();assert(out/'samples.adpcm').read_bytes()==adpcm;assert(out/'staged.vh').read_bytes()==vh
 assert old['certificate']['status']=='CONDITIONAL_RR0_GATE_LOWERED_PROFILE_NOT_GAME_READY'and old['certificate'].get('capability')is None
 # Actual unchanged clock/gate/tempo C executes both streams through first+2steady.
 subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-O2','-shared','-fPIC','-I'+str(D),str(P/'trace_clock.c'),*[str(D/n)for n in ['srwf_layer_clock.c','srwf_layer_stream.c','srwf_source_tempo.c']],'-o',str(P/'trace_clock.so')],check=True)
 newrows,newstats=trace(out,src,pair['profile'],3);oldrows,oldstats=trace(cache,src,pair['profile'],3)
 # Onsets+controls are byte-identity tuples except duration; their exact SOURCE
 # STEP and unique IDs are equal, not just event order or nominal song duration.
 onsets=lambda rows:[r[:5]+r[6:]for r in rows if r[0]in(1,3)]
 assert onsets(newrows)==onsets(oldrows)
 certs={r['region']:r for r in cert['regions']};scenarios=[]
 for onset,gate,service,extra in [(0,0,0,0),(8,0,8,0),(735,0,735,0),(0,735,735,1536),(0,0,0,None)]:scenarios.append(synthetic_capacity(newrows,certs,newstats['source_steps'],onset,gate,service,extra))
 summary=dict(status='PASS_ORIGINAL_STREAMS_ACTUAL_C_CLOCK_REPLAY',capability=bc.CAPABILITY,certificate_digest=cert['certificate_digest'],new_stream_replay=newstats,old_conditional_stream_replay=oldstats,complete_first_plus_two_steady_onsets_and_controls_equal=True,new_onset_count=sum(r[0]==1 for r in newrows),new_gate_off_count=sum(r[0]==2 for r in newrows),capacity_scenarios=scenarios,source_sha256={str(p.relative_to(bc.ROOT)):bc.sha(p.read_bytes())for p in [P/'build_converter.py',P/'test_converter.py',P/'trace_clock.c',*[D/n for n in ['srwf_layer_clock.c','srwf_layer_stream.c','srwf_source_tempo.c']]]},limits=['C source-clock replay is real code, callbacks are synthetic; no native allocator/Flush/SPU instruction execution here.','88samples/source-step plus delivery/ENDX delays are explicit ideal scenarios, not timing facts or a universal <=24voice proof.','No-ENDX scenario deliberately exposes unbounded retained RR0 pressure; actual allocator steals and force recovery require independent integration.','Non-RR0 release tails and foreign SE/native voice contention are not included in modeled occupancy.','Source-derived streams/plans/traces remain private; report includes counts/hashes only.'])
 bc.save(P/'converter-tests.json',summary);print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
