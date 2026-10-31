"""Native-v2.20 layer resolution and variable table planning, NOT a player.
No audio emission. Source regions retain independent identity even when PCM is shared.
Fresh bank0/program0 unless explicit carried program state; unsupported bank and FM refuse.
"""
import copy

def assign_lanes(regions):
 """Stable source-order interval coloring, no overlapping key ranges per lane."""
 lanes=[];mapping={}
 for r in regions:
  lo,hi=r['key_low'],r['key_high']
  if not r['valid']:continue
  for lane,items in enumerate(lanes):
   if all(hi<x['key_low'] or lo>x['key_high']for x in items):break
  else:lane=len(lanes);lanes.append([])
  lanes[lane].append(r);mapping[r['region_offset']]=lane
 return lanes,mapping

def plan(seq,bank,initial_programs=None):
 if seq['status'] not in ('validated_end','validated_first_loop'):raise ValueError('incomplete sequence')
 if bank['instrument_count']!=len(bank['instruments']):raise ValueError('instrument count')
 programs=[0]*16 if initial_programs is None else list(initial_programs)
 if len(programs)!=16 or any(not isinstance(p,int) or not 0<=p<bank['instrument_count'] for p in programs):raise ValueError('invalid initial program state')
 region_rows=[];samples=[];sample_ids={};by_offset={};lane_maps={};lanes_by_program={}
 for ins in bank['instruments']:
  lanes,lane_map=assign_lanes(ins['regions']);lane_maps[ins['program']]=lane_map;lanes_by_program[ins['program']]=lanes
  for r in ins['regions']:
   if not r['valid']:continue
   geometry=(r['sample_relative_offset'],r['pcm_bits'],r['pcm_frames'],r['loop_start_frames'],r['loop_mode'])
   if geometry not in sample_ids:sample_ids[geometry]=len(samples);samples.append({'sample_id':len(samples),'source_geometry':list(geometry)})
   row=copy.deepcopy(r);row.update(region_id=len(region_rows),sample_id=sample_ids[geometry],source_program=ins['program'],lane=lane_map[r['region_offset']]);region_rows.append(row);by_offset[ins['program'],r['region_offset']]=row
 notes=[];diagnostics=[];controls=[];silent_notes=[]
 timeline=sorted([(e['event_order'],False,e)for e in seq['events']]+[(n['event_order'],True,n)for n in seq['notes']])
 for _,is_note,x in timeline:
  ch=x.get('channel',0)
  if not 0<=ch<16:raise ValueError('channel')
  if not is_note:
   if x['type']=='program':
    if x['value']>=len(programs)*8:raise ValueError('program data outside MIDI range')
    if x['value']>=bank['instrument_count']:diagnostics.append({'event_order':x['event_order'],'kind':'invalid_program_retains_previous'});controls.append(copy.deepcopy(x));continue
    programs[ch]=x['value']
   elif x['type']=='controller':
    if x['controller']==32 and x['value']!=0:raise ValueError('unresolved external bank')
    if x['controller'] in (0,5,6,98,99):diagnostics.append({'event_order':x['event_order'],'kind':'source_diagnostic_only_controller'})
   controls.append(copy.deepcopy(x));continue
  if x['velocity']==0:raise ValueError('zero-velocity note-off semantics need dedicated resolver')
  p=programs[ch];ins=bank['instruments'][p]
  if len(ins['regions'])>128:raise ValueError('negative native layer count')
  if ins['pitchbend_range']&0x70:raise ValueError('source rejects instrument mode')
  rr=[r for r in ins['regions']if r['key_low']<=x['key']<=r['key_high']]
  if len(rr)>32:raise ValueError('native layer collection overflow')
  if not rr:
   diagnostics.append({'event_order':x['event_order'],'kind':'source_no_matching_region_no_voice'})
   silent=copy.deepcopy(x);silent['program']=p;silent_notes.append(silent);continue
  if rr[0]['unity_key']&128:raise ValueError('FM layer allocation unsupported')
  for layer,r in enumerate(rr):
   if not r['valid'] or not r['sample_in_bounds']:raise ValueError('unsupported source region')
   row=by_offset[p,r['region_offset']];n=copy.deepcopy(x);n.update(program=p,region_id=row['region_id'],sample_id=row['sample_id'],layer_index=layer,layer_count=len(rr),lane=row['lane']);notes.append(n)
 pairs=sorted({(n['program'],n['channel'])for n in notes});native=[];lookup={}
 for p,ch in pairs:
  for lane,regions in enumerate(lanes_by_program[p]):
   if len(regions)>16:raise ValueError('native tone count exceeds16; explicit further splitting required')
   idx=len(native)
   if idx>=128:raise ValueError('native program capacity exceeded')
   lookup[p,ch,lane]=idx;native.append({'native_program':idx,'source_program':p,'channel':ch,'lane':lane,'region_ids':[by_offset[p,r['region_offset']]['region_id']for r in regions]})
 for n in notes:n['native_program']=lookup[n['program'],n['channel'],n['lane']]
 return {'notes':notes,'silent_notes':silent_notes,'controls_and_flow':controls,'regions':region_rows,'samples':samples,'native_programs':native,'diagnostics':diagnostics,'controls_preserved_raw':True,'raw_controls_executable_without_resolution':False,'instrument_parameters':[{k:i[k]for k in ['program','pitchbend_range','portamento','volume_bias']if k in i}for i in bank['instruments']],'final_program_state':programs,'scope':'one traversal variable source plan; use plan_loop_carry for following-loop program mapping; no SFSC v2, VAB, PCM, or runtime emission'}


def plan_loop_carry(seq,bank):
 """Resolve first pass and stable subsequent loop with source channel state held.
 0x82 handler (SDDRVS v2.20 0x5546..5566) updates only time/sequence pointer.
 This is program/region planning, NOT full controller/voice continuation.
 """
 first=plan(seq,bank)
 if seq['status']=='validated_end':return {'first':first,'loop':None}
 starts=[e for e in seq['events']if e['type']=='loop_start']
 if len(starts)!=1:raise ValueError('single loop boundary required')
 boundary=starts[0]['event_order']
 loopseq=dict(seq,notes=[n for n in seq['notes']if n['event_order']>boundary],events=[e for e in seq['events']if e['event_order']>boundary])
 repeat=plan(loopseq,bank,first['final_program_state'])
 stable=plan(loopseq,bank,repeat['final_program_state'])
 if repeat!=stable:raise ValueError('loop program mapping did not reach a fixed point')
 return {'first':first,'loop':repeat,'loop_start_event_order':boundary,'scope':'program/region carry only; controller, tempo and active voice carry not implemented'}
