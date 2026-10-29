from pathlib import Path
import sys,struct,json,collections,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from ss_control_analysis import decode_layer
from ps1_analysis_scsp_dsp import fields
from effect_routing import inspect_exb,classify,mixer_after_host
raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes();assert hashlib.sha256(raw).hexdigest()=='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
targets=[1,5,6,10,18,23,24,25,29,32,35,40,41,45,46,49,52,53,54,62]
programs={};records=[];base_dsp=None
for rec in range(65):
 t,s,e,end=struct.unpack_from('>4I',raw,16*rec);tone=raw[t:s];fx=raw[e:end];dsp=inspect_exb(fx);bank=inspect(tone);base=s+struct.unpack_from('>I',raw,s+2)[0];seq=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],e);plans=plan_loop_carry(seq,bank)
 used=collections.Counter(n['region_id']for phase in ('first','loop')if plans[phase]for n in plans[phase]['notes']);mix,vel=struct.unpack_from('>2H',tone);tables=[list(tone[x:x+18])for x in range(mix,vel,18)];assert all(len(x)==18 for x in tables)
 initial=tables[0];host=mixer_after_host(initial,[(i,0xe0)for i in range(5)])
 if base_dsp is None:base_dsp=fx
 h=dsp['exb_sha256']
 if h not in programs:
  cof=struct.unpack_from('>64H',fx,64);mad=struct.unpack_from('>32H',fx,192);ops=[fields(struct.unpack_from('>4H',fx,320+8*i))for i in range(26)];ci=sorted({x['coef']for x in ops if x['ysel']==1});mi=sorted({x['masa']for x in ops if x['mwt']or x['mrd']});signature=fx[320:528]+b''.join(struct.pack('>H',cof[i])for i in ci)+b''.join(struct.pack('>H',mad[i])for i in mi)
  programs[h]=dict(**dsp,records=[],section_byte_differences_vs_fx2={name:sum(a!=b for a,b in zip(base_dsp[x:y],fx[x:y]))for name,x,y in [('header',0,64),('coef',64,192),('madrs',192,256),('reserved',256,320),('microprogram',320,1344)]},first26_bus1_block_signature=hashlib.sha256(signature).hexdigest(),first26_signature_scope='Instructions plus directly indexed coefficient/address values, not proof of no later crossfeed.')
 programs[h]['records'].append(rec);regions=[]
 for rid,r in enumerate(plans['first']['regions']):
  d=decode_layer(tone[r['region_offset']:r['region_offset']+32])['routing'];policy=classify(dsp,d['effect_input_select'],d['effect_input_mix_level'])
  regions.append(dict(region=rid,source_program=r['source_program'],used_layer_notes=used[rid],**policy))
 records.append(dict(record=rec,target_new_effect_refusal=rec in targets,dsp_sha256=h,dsp_name=dsp['name'],mixer_tables=len(tables),selected_table_index_for_isolated_bank0_profile=0,tone_mixer_return_levels=[x>>5 for x in initial],tone_mixer_return_pans=[x&31 for x in initial],host_override_0_through4_expected_words=host,host_override_return_levels=[x>>5 for x in host],regions=regions,unread_nonzero_send_regions=[x['region']for x in regions if x['status']=='source_bus_unread_dry'],live_non1_send_regions=[x['region']for x in regions if x['status']=='live_source_bus_requires_separate_effect_mapping']))
r=dict(source_sha256=hashlib.sha256(raw).hexdigest(),programs=list(programs.values()),records=records,target_records_all_non1_sends_proven_unread=[r['record']for r in records if r['record']in targets and not r['live_non1_send_regions']],target_records_requiring_live_bus_mapping=[r['record']for r in records if r['record']in targets and r['live_non1_send_regions']],all65_bus0_reader_programs=[p['exb_sha256']for p in programs.values()if'0'in p['all_ira_mixs_reads']],scope='Static source EXB/mixer/region routing; no runtime media edits or effect audio-equivalence claim',limits=['Original-host command88 overrides can enable returns that the tone mixer table initializes at zero.','Known isolated reference selects bank0 mixer then overrides0..4; full-game active SE bank and later host commands may differ.','Legacy bus1 mapping is already a binary-send/native-global-reverb approximation; its existence is not acceptance of new buses.','Snapshotting/fixing MPROG at source start is a prerequisite for the unread-bus proof.'])
(P/'inventory.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:r[k]for k in ('target_records_all_non1_sends_proven_unread','target_records_requiring_live_bus_mapping','all65_bus0_reader_programs')},indent=2))
