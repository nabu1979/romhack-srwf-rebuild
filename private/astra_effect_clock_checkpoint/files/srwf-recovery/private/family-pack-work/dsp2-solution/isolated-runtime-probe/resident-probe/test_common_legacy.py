"""Run current locked common host scenarios against isolated candidate; no cache/media edits."""
from pathlib import Path
import sys,subprocess,json
R=Path(__file__).resolve().parent
Q=R.parent
root=Q.parents[4]
P=root/'srwf-recovery/private/astra-common-converter/common-current'
sys.path.insert(0,str(P));import suite
lock=suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
out=R/'legacy-common-test';out.mkdir(exist_ok=False);g=out/'generated';g.mkdir()
(g/'adapter_fixture.c').write_bytes((suite.D/'test_layer_native.c').read_bytes())
s=(suite.N/'test_player.c').read_text()
for old,new in [('\"generated/test_layer_native.c\"','\"adapter_fixture.c\"'),('int main(int argc,char**argv)','int bridge_fixture_tests(int argc,char**argv)')]:
 if s.count(old)!=1:raise ValueError('fixture transform boundary')
 s=s.replace(old,new)
(g/'bridge_fixture.c').write_text(s)
test=out/'test_common_player.c';test.write_bytes((suite.C/'test_common_player.c').read_bytes())
files=[root/'srwf-recovery/private/reconstruction-v5/src/srwf_layer_native.c' if f.name=='srwf_layer_native.c' else Q/f.name if f.name in ('lfo_player.c','layer_profile_v2.c') else R/f.name if f.name in ('resident_bank.c','common_player_v2.c') else f for f in suite.SOURCES]
flags=suite.FLAGS[:2]+['-I',str(R),'-I',str(Q),'-I',str(root/'srwf-recovery/private/reconstruction-v5/src')]+suite.FLAGS[2:]
exe=out/'test';subprocess.run(flags+[str(test),*map(str,files),'-o',str(exe)],env=suite.ENV,check=True)
rows=[]
for i in range(5):
 r=subprocess.run([str(exe),str(suite.DRIVER),str(i)],env=suite.ENV,text=True,capture_output=True); row=dict(scenario=i,returncode=r.returncode,stdout=r.stdout,stderr=r.stderr);rows.append(row)
 if r.returncode:raise RuntimeError(row)
if rows!=lock['golden']['host_scenarios']:raise ValueError('legacy scenario changed')
suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
(out/'results.json').write_text(json.dumps({'status':'PASS_ISOLATED_CANDIDATE_LEGACY_FIVE_GOLDEN_SCENARIOS','scenarios':len(rows),'source_lock_preserved':True,'limitations':['Does not select effect policy','Not all-catalog or audio','ASan/UBSan, LSan disabled due ptrace']},indent=2)+'\n')
print((out/'results.json').read_text())
