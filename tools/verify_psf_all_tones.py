"""Bounded song-wide native tone-selection regression; no hardware audio proof.
Private inputs are loaded by verify_psf_native_keyon; outputs stay private.
"""
import sys,json,contextlib,io,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'tools'))
with contextlib.redirect_stdout(io.StringIO()):import verify_psf_native_keyon as a
m=a.m;baseline=bytes(m.mem);e=json.load(open(ROOT/'private/native_trial_data/retimed_events.json'));t=json.load(open(ROOT/'private/native_trial_data/source_tables.json'));inst=json.load(open(ROOT/'private/converted_mio_trial/instruments.json'))
combinations=sorted(set((n['program'],n['channel'],n['key'],n['sample_id'])for n in e['notes']));rows=[]
for program,ch,key,sample in combinations:
 m.mem[:]=baseline;m.executed.clear();m.writes.clear();m.load_hazards.clear()
 p=t['vab_program'][program][ch];r=a.execute(0x800fea48,[0,1,p,key,127,64]);mask=r['result'];voices=[i for i in range(24)if mask>0 and(mask>>i)&1]
 expected=(0x173f0+inst['samples'][sample]['bank_offset'])//8
 selected=[m.get(0x80150fc0+i*16+6,2)for i in voices]
 rows.append(dict(program=program,channel=ch,key=key,sample=sample,native_program=p,result=mask,voices=voices,expected_sample_address=expected,actual_sample_addresses=selected,match=len(voices)==1 and selected==[expected]))
assert all(r['match']for r in rows),[r for r in rows if not r['match']]
result=dict(scope='actual original KeyOn instruction model per unique song program/channel/key/sample; native preload CD/SPU I/O stubbed; not audio',cases=len(rows),all_sample_addresses_match=True,rows=rows)
open(ROOT/'private/all_native_tones.json','w').write(json.dumps(result,indent=2));print('PASS',len(rows),'unique native tone selections covering',len(e['notes']),'score notes')
