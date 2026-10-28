"""Private catalog -> passive real C layer_clock trace. No audio/native effects.
All first traversals treated as finite diagnostic streams, then gates drain.
Fields unrelated to scheduling use neutral placeholders; no conversion claim.
"""
import hashlib,json,struct,subprocess
from pathlib import Path
from ss_analysis_sequences import parse_stream
from ss_analysis_tones import inspect
from ss_layer_plan import plan
from layer_score import encode
ROOT=Path(__file__).resolve().parents[1]
def main():
 raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
 if hashlib.sha256(raw).hexdigest()!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
 folder=ROOT/'private/layer_pending_windows';folder.mkdir(exist_ok=True)
 checked=['driver/srwf_layer_clock.c','driver/srwf_layer_clock.h','driver/srwf_layer_stream.c','driver/srwf_source_tempo.c','tools/layer_pending_window_probe.c']
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in checked}
 subprocess.run(['cc','-std=c99','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT/'driver'),str(ROOT/'tools/layer_pending_window_probe.c')]+[str(ROOT/'driver'/n)for n in ['srwf_layer_clock.c','srwf_layer_stream.c','srwf_source_tempo.c']]+['-o',str(folder/'probe')],check=True)
 reports=[]; alternatives={hz:[] for hz in (120,240,1000)}
 for record in range(65):
  t,s,e,_=struct.unpack_from('>4I',raw,record*16);base=s+struct.unpack_from('>I',raw,s+2)[0];ppqn,nt,normal,loop=struct.unpack_from('>4H',raw,base)
  seq=parse_stream(raw,base+normal,e);p=plan(seq,inspect(raw[t:s]));rows=[];groups=[]
  for n in p['notes']:
   rows.append(dict(type='note',tick=n['tick'],channel=n['channel'],key=n['key'],velocity=n['velocity'],program=0,sample=0,pitch=4096,region=0,duration=n['duration']))
   groups.append(n['layer_count']if n['layer_index']==0 else 0)
  stream=encode(rows,ppqn=ppqn,loop_start_tick=None,end_tick=seq['end_tick'],profile=dict(program_count=1,sample_count=1,regions=[dict(program=0,sample=0)]))
  silent=[dict(n,before_event_index=sum(x['event_order']<n['event_order'] for x in p['notes'])) for n in p['silent_notes']]
  first_tick=min([n['tick'] for n in p['notes']+p['silent_notes']],default=seq['end_tick'])
  header=struct.pack('<6I',nt,(loop-8)//8,len(stream),len(groups),first_tick*256,len(silent))
  tempos=b''.join(struct.pack('<II',*x)for x in struct.iter_unpack('>II',raw[base+8:base+normal]))
  path=folder/'input.bin';path.write_bytes(header+tempos+stream+bytes(groups)+b''.join(struct.pack('<5I',n['before_event_index'],n['tick'],n['duration'],n['channel'],n['key'])for n in silent))
  report=json.loads(subprocess.check_output([str(folder/'probe'),str(path)]));report.update(record=record,source_notes=len(seq['notes']),resolved_layers=len(rows),silent_source_notes=len(silent));reports.append(report)
  for hz in alternatives:
   alt=json.loads(subprocess.check_output([str(folder/'probe'),str(path),str(hz)]));alternatives[hz].append(alt)
 if hashes!={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in checked}:raise ValueError('source changed during probe; rerun required')
 out=dict(source_sha256=hashlib.sha256(raw).hexdigest(),probe_code_sha256=hashes,scope='host real layer_clock passive first-traversal scheduling with explicit 60Hz batching scenario; not actual IRQ/cadence/audio observation',
  assumptions=['Fresh explicit source snapshot; first tempo duration<<8, first note tick<<8.',
   'Source eligible update=88/44100 second; native callback assumed exact60Hz with zero rational phase.',
   'Looping sources truncated only for this diagnostic at first traversal end, remaining gates drained.',
   'Notes retain actual ticks/duration/layers; program/sample/pitch placeholders and omitted controls cannot produce audio.',
   'Silent source notes retain exact source ordering and timer occupancy; no native voice emitted.',
   'No native voice capacity, allocator, queue delay, or sample retirement is simulated.'],
  hypothetical_commit_rate_comparison={str(hz):dict(completed=sum(x['completed']for x in data),same_window_on_off=sum(x['same_window_on_off']for x in data),affected_records=sum(bool(x['same_window_on_off'])for x in data))for hz,data in alternatives.items()},
  summary=dict(records=65,completed=sum(x['completed']for x in reports),affected_records=[x['record']for x in reports if x['same_window_on_off']],
   same_window_on_off=sum(x['same_window_on_off']for x in reports),total_layer_ons=sum(x['layer_ons']for x in reports),
   failed_records=[dict(record=x['record'],status=x['status'])for x in reports if not x['completed']]),records=reports)
 (ROOT/'manifests/layer-pending-windows.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out['summary'],indent=2))
if __name__=='__main__':main()
