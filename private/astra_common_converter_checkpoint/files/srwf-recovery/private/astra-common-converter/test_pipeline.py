"""Original-source local regressions; no private data embedded in test code."""
from pathlib import Path
import hashlib,json,sys,tempfile
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
from common_pipeline import *
raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
results=[]
for rec in (0,27,30,31,37,38,39,48,64):
 src=parse_record(raw,driver,rec);old=ROOT/f'srwf-recovery/private/timer-all65-drybuild/layer-{rec}'
 p=profile(rec,src['tone'],src['bank'],driver,src['plans'])
 assert p['c']==(old/'profile.c').read_text(),('profile',rec)
 assert p['keyfits']==json.loads((old/'keyfits.json').read_text()),('fit',rec)
 assert p['mapping']==json.loads((old/'native-mapping.json').read_text()),('mapping',rec)
 ins=json.loads((old/'instruments.json').read_text())
 b,r=stage_vab(src['plans'],ins['samples'],(old/'samples.adpcm').read_bytes(),p['keyfits'],src['tone'])
 assert b==(old/'staged.vh').read_bytes(),('VAB',rec)
 compact=reachable(src['plans'])
 assert sum(len(p['notes'])for p in phases(compact))==sum(len(p['notes'])for p in phases(src['plans']))
 results.append(dict(record=rec,profile_c_sha256=sha(p['c'].encode()),staged_vh_sha256=sha(b),keyfits=len(p['keyfits']),byte_identical=True))
 print('legacy byte parity',rec,flush=True)
# Every source record must preserve all musical events under reachability pruning,
# including loopless registrations and the 3 sample/pitch refusal cases.
for rec in range(65):
 src=parse_record(raw,driver,rec);compact=reachable(src['plans'])
 for a,b in zip(phases(src['plans']),phases(compact)):
  assert a['silent_notes']==b['silent_notes'] and a['controls_and_flow']==b['controls_and_flow']
 assert (compact['loop'] is None)==(rec in (46,48,56,61))
report=dict(status='PASS',legacy_byte_parity=results,reachable_all_registration_checks=65,limits=['No media or audio-quality acceptance.','Sample encoding itself reused existing converter.'])
(P/'pipeline-regression.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
