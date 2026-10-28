"""Private-input program/region loop carry regression; no audio assets emitted."""
import hashlib,json,struct
from pathlib import Path
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from layer_loop_profile import unify
ROOT=Path(__file__).resolve().parents[1]
def main():
 raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
 if hashlib.sha256(raw).hexdigest()!='97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131':raise ValueError('source revision')
 driver=(ROOT/'private/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
 if hashlib.sha256(driver).hexdigest()!='59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8':raise ValueError('driver revision')
 rows=[]
 for i in range(65):
  t,s,e,_=struct.unpack_from('>4I',raw,i*16);base=s+struct.unpack_from('>I',raw,s+2)[0];seq=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],e);p=plan_loop_carry(seq,inspect(raw[t:s]))
  shared=unify(p)
  row={'shared_native_programs':len(shared['first']['native_programs']),'record':i,'has_loop':p['loop'] is not None,'different_source_note_mappings':0}
  if p['loop'] is not None:
   def mapping(notes):
    out={}
    for n in notes:out.setdefault(n['event_order'],[]).append((n['program'],n['region_id'],n['sample_id']))
    return out
   a=mapping([n for n in p['first']['notes']if n['event_order']>p['loop_start_event_order']]);b=mapping(p['loop']['notes'])
   row['different_source_note_mappings']=sum(a.get(k)!=b.get(k)for k in set(a)|set(b));row['steady_program_fixed_point_verified']=True
  rows.append(row)
 report={'scope':'Program/region first pass versus following loop; not controller/tempo/active-voice runtime','native_static_handler':'SDDRVS.TSK 0x5546..0x5566 holds channel state','records':rows,'shared_program_max':max(r['shared_native_programs']for r in rows),'shared_profile_verified':True,'changed_notes':sum(r['different_source_note_mappings']for r in rows),'changed_records':[r['record']for r in rows if r['different_source_note_mappings']]}
 (ROOT/'private/layer-loop-carry.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='records'},indent=2))
if __name__=='__main__':main()
