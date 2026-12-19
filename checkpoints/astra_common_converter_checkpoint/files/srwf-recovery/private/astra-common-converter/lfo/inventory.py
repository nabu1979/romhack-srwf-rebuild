"""Read-only F LFO catalogue/CC1 gate-exposure audit. No assets or default change."""
from pathlib import Path
import hashlib,json,struct,sys,collections
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from ss_control_analysis import decode_layer
from scsp_lfo import frequency_hz,period,decode
from lfo_usage import analyze
raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
rows=[];freq=collections.defaultdict(lambda:dict(regions=[],pitch_regions=0,amp_regions=0,wheel_gated_regions=0,ungated_regions=0,first_layer_notes=0,steady_layer_notes=0,gate_active_layer_notes_with_cc1_on=0))
for rec in range(65):
 t,s,e,_=struct.unpack_from('>4I',raw,rec*16);tone=raw[t:s];bank=inspect(tone);base=s+struct.unpack_from('>I',raw,s+2)[0];seq=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],e);plans=plan_loop_carry(seq,bank)
 used={n['region_id']for phase in ('first','loop')if plans[phase]for n in plans[phase]['notes']};regions=plans['first']['regions']
 for rid in sorted(used):
  r=regions[rid];d=decode_layer(tone[r['region_offset']:r['region_offset']+32]);l=d['hardware_lfo'];packed=struct.unpack_from('>H',tone,r['region_offset']+20)[0];c=decode(packed)
  if not(c.pitch_depth or c.amp_depth):continue
  counts={}; cc1=[];n_on=0
  for phase in ('first','loop'):
   p=plans[phase]
   if p is None:counts[phase]=0;continue
   notes=[n for n in p['notes']if n['region_id']==rid];counts[phase]=len(notes)
   ons=[x for x in p['controls_and_flow']if x['type']=='controller'and x['controller']==1 and x['value']&64]
   affected=[]
   for n in notes:
    hits=[x['event_order']for x in ons if x['channel']==n['channel']and(n['tick'],n['event_order'])<(x['tick'],x['event_order'])and x['tick']<n['tick']+n['duration']]
    if hits:affected.append(dict(note_event_order=n['event_order'],cc1_event_orders=hits))
   cc1.append(dict(traversal=phase,gate_active_layer_notes_with_cc1_on=len(affected),note_witnesses=affected))
   n_on+=len(affected)
  gate=d['driver_flags']['hardware_lfo_modulation_wheel_gate'];hz=frequency_hz(c.frequency)
  row=dict(record=rec,region=rid,source_program=r['source_program'],source_region_offset=r['region_offset'],hardware_word=packed,frequency_code=c.frequency,period_samples=period(c.frequency),frequency_hz=float(hz),frequency_exact=[hz.numerator,hz.denominator],pitch_wave=l['pitch_wave'],pitch_depth=c.pitch_depth,amp_wave=l['amp_wave'],amp_depth=c.amp_depth,reset_bit=c.reset,wheel_gated=gate,new_note_depths_enabled=not gate,first_layer_notes=counts['first'],steady_layer_notes=counts['loop'],cc1_gate_window_exposure=cc1,above_60hz_nyquist=hz>30)
  row['reachability']=analyze(plans,rid,packed,gate)
  rows.append(row);f=freq[c.frequency];f['regions'].append([rec,rid]);f['pitch_regions']+=bool(c.pitch_depth);f['amp_regions']+=bool(c.amp_depth);f['wheel_gated_regions']+=gate;f['ungated_regions']+=not gate;f['first_layer_notes']+=counts['first'];f['steady_layer_notes']+=counts['loop'];f['gate_active_layer_notes_with_cc1_on']+=n_on
summary=[]
for code,f in sorted(freq.items()):
 hz=frequency_hz(code);alias=abs((float(hz)+30)%60-30)
 summary.append(dict(code=code,period_samples=period(code),hz=float(hz),exact_hz=[hz.numerator,hz.denominator],region_count=len(f['regions']),above_60hz_nyquist=hz>30,ideal_uniform60hz_fundamental_alias_hz=alias,**f))
report=dict(source_sha256=hashlib.sha256(raw).hexdigest(),used_modulated_regions=len(rows),used_noise_regions=sum(x['pitch_wave']=='noise'or x['amp_wave']=='noise'for x in rows),used_reset_bit_regions=sum(x['reset_bit']for x in rows),frequencies=summary,regions=rows,above_nyquist_regions=[{k:x[k]for k in ('record','region','source_program','frequency_code','frequency_hz','pitch_wave','pitch_depth','amp_depth','wheel_gated','first_layer_notes','steady_layer_notes')}for x in rows if x['above_60hz_nyquist']],provably_depths_off_regions=[[x['record'],x['region']]for x in rows if x['reachability']['depths_proven_always_off']],legacy_unsupported_lfo_regions_after_proof=[[x['record'],x['region']]for x in rows if not x['reachability']['depths_proven_always_off']and(x['frequency_code']!=20 or x['pitch_depth']not in(0,4)or x['pitch_wave']=='noise'or x['amp_wave']=='noise')],scope='First and steady source layer metadata plus local gate-window CC1 evidence, not runtime modulation/voice ownership/quality certification',limits=['CC1 exposure is restricted to explicit note gate windows, excludes release tails and carry-in voices, and does not prove when hardware outputs change.','New wheel-gated notes start with depths off irrespective of prior CC1. Ungated voices start with tone depths active.','All source waveform harmonics can exceed 30 Hz even if their fundamental does not.','Frequency aliases are ideal uniform 60 Hz samples, not an actual captured PS waveform.'])
(P/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k]for k in ('used_modulated_regions','used_noise_regions','used_reset_bit_regions','above_nyquist_regions')},indent=2))
for f in summary:print({k:f[k]for k in ('code','hz','region_count','pitch_regions','amp_regions','wheel_gated_regions','ungated_regions','gate_active_layer_notes_with_cc1_on')})
