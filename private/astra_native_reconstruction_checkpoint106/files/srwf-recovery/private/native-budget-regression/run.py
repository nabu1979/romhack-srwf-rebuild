from pathlib import Path
import sys,subprocess,json,hashlib,time
if not __debug__:raise RuntimeError('Assertions required')
P=Path(__file__).resolve().parent;F=P.parent/'reconstruction-v5';A=P.parent/'astra-common-converter'
sys.path.insert(0,str(A/'common-current'));import suite
sys.path.insert(0,str(F));from prepare_canonical_candidate import verify_candidate
suite.verify_sources();verify_candidate(F/'canonical-candidate-v3','2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab')
original=F/'catalog-tests/catalog_diff.c';text=original.read_text();assert text.count('steps,10000,now')==1 and text.count('g,10000,now')==1
text=text.replace('steps,10000,now','steps,64,now').replace('g,10000,now','g,64,now');test=P/'catalog_budget64.c';test.write_text(text)
old=F/'catalog-tests/run-02-nominal';objs=sorted((old/'build').glob('unit-*.o'));assert len(objs)==90,len(objs)
flags=suite.FLAGS[:1]+['-I',str(F/'src')]+suite.FLAGS[1:]+['-fno-pie','-no-pie'];wrap=['sov_apply_locked','srt_apply_locked','sln_on','sln_off','sln_control','sln_cancel']
exe=P/'catalog_budget64';cmd=flags+[str(test),*map(str,objs),*[f'-Wl,--wrap={x}'for x in wrap],'-o',str(exe)];subprocess.run(cmd,env=suite.ENV,check=True)
t=time.monotonic()
with (P/'result.jsonl').open('w')as out,(P/'stderr.log').open('w')as err:r=subprocess.run([str(exe),'1'],stdout=out,stderr=err,env=suite.ENV)
assert r.returncode==0,(r.returncode,(P/'stderr.log').read_text())
rows=[json.loads(x)for x in(P/'result.jsonl').read_text().splitlines()];ref=[json.loads(x)for x in(old/'callback_once_refresh.jsonl').read_text().splitlines()];assert rows==ref
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={'status':'PASS_ALL65_NATIVE_EVENT_BUDGET_64','registrations':65,'comparison':'Exact JSON rows equal to frozen budget10000 callback regression','elapsed_seconds':time.monotonic()-t,'summary':rows[-1],'test_source_sha256':h(test),'original_test_source_sha256':h(original),'reference_output_sha256':h(old/'callback_once_refresh.jsonl'),'result_output_sha256':h(P/'result.jsonl'),'object_sha256':{str(x):h(x)for x in objs},'limits':['Host synthesized allocator, not actual native execution or audio','Reuses verified nominal all65 host objects; does not test entry wrapper','All65 descriptors tested;14effect VABrefusals remain']}
(P/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='object_sha256'},indent=2))
