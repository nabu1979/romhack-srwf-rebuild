"""Read-only current65 metadata census; outputs only own counts/IDs/hashes.
Does not regenerate music, alter assets/admission or qualify audio.
"""
from pathlib import Path
import hashlib,json,struct,collections
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
C=ROOT/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache'
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
inputs={}
def read(path):
 inputs[str(path.relative_to(ROOT))]=sha(path);return json.loads(path.read_text())
batch=read(C/'batch-report.json');admitted=set(batch['asset_candidates']);assert len(admitted)==51
rows=[];groups=collections.defaultdict(list);bus_groups=collections.defaultdict(list)
for record in range(65):
 d=C/f'record-{record}';plans=read(d/'shared-plans.json');lfos=read(d/'lfo-diagnostics.json')
 rr0={};buses=set()
 for phase in ('first','loop'):
  q=plans.get(phase)
  if not q:continue
  used={n['region_id']for n in q['notes']}
  for r in q['regions']:
   if r['region_id']not in used:continue
   if r['adsr']['release']==0:
    rr0[r['source_region_id']]=dict(loop_mode=r['loop_mode'],source_rr=0)
   effect=r['effect_send_byte'];bus=effect>>3
   if effect&7 and bus not in(0,1):buses.add(bus)
 compile_path=d/'compile-report.json'
 if record in admitted:
  compiled=read(compile_path);eg=compiled['candidate_extended_envelope'];lfo=compiled['extended_lfo_runtime_required']
  family=('extendedEG'if eg else'baseEG')+'+'+('extendedLFO'if lfo else'baseLFO')
  groups[family].append(record)
 else:eg=lfo=None;family='VAB-refused'
 if buses:bus_groups[','.join(map(str,sorted(buses)))].append(record)
 rows.append(dict(record=record,asset_admitted=record in admitted,audio_accepted_for_all_F=False,family=family,extended_envelope=eg,extended_lfo=lfo,rr0_source_regions=sorted(rr0),rr0_modes=sorted({x['loop_mode']for x in rr0.values()}),active_non1_effect_buses=sorted(buses),active_lfo_regions=len(lfos),max_lfo_hz_metadata=max((x['lfo']['frequency_hz']for x in lfos),default=0)))
assert [x['record']for x in rows if x['rr0_source_regions']]==[9]
assert bus_groups['2']==[10] and len(bus_groups['4'])==13
raw_path=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN';raw=raw_path.read_bytes();original_sha=hashlib.sha256(raw).hexdigest();assert original_sha=='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
exb=collections.defaultdict(list)
for record in bus_groups['4']:
 _,_,start,end=struct.unpack_from('>4I',raw,16*record)
 exb[hashlib.sha256(raw[start:end]).hexdigest()].append(record)
result=dict(status='READ_ONLY65_CLASSIFICATION_NOT_ADMISSION_OR_AUDIO_CHANGE',registrations=65,asset_admitted_records=sorted(admitted),asset_refused_records=[x['record']for x in rows if not x['asset_admitted']],admitted_feature_families=dict(groups),active_non1_bus_records=dict(bus_groups),rr0_registered_records=[9],additional_current_rr0_records=0,rr0_certified_regions_only={'9':[0,9]},above30Hz_metadata_records=[x['record']for x in rows if x['max_lfo_hz_metadata']>30],bus4_same_full_EXB_hash_groups=dict(exb),source_bgm_sha256=original_sha,rows=rows,input_metadata_sha256=inputs,script_sha256=sha(Path(__file__)),limits=['65 registrations are not65 distinct confirmed song titles','51 admitted means existing asset/VAB candidate gate, not51 accepted in-game audio tracks','Feature families overlap special sample/velocity/envelope/LFO/routing work; no silent flattening of refused buses','RR0 census uses reachable notes in first andloop plans; onlyrecord9 occurs, so there is no second RR0 registration to unlock','Same EXB byte hash allows shared semantic investigation only; per-registration controls/mixer/input/time/resource certificate still required','No original score/sample/microprogram bytes or waveforms written; no feature code/media/GUI/repository/publication'])
(P/'census.json').write_text(json.dumps(result,indent=2)+'\n')
print('65 registrations;51 admitted/14 refused;RR0 only9;bus2 only10;bus4 thirteen;high-frequency fundamental only14')
