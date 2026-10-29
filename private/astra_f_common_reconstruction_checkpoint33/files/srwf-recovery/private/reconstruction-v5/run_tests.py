"""Rebuilt callback optimization; no old lock or evidence is rewritten."""
if not __debug__:
 raise RuntimeError('Verification requires assertions; Python -O is not supported')
from pathlib import Path
import argparse,importlib.util,json,os,subprocess,sys,hashlib
P=Path(__file__).resolve().parent;A=P.parent/'astra-common-converter'
sys.path.insert(0,str(A/'common-current'));import suite
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 lock=suite.verify_sources();suite.verify_original('SDDRVS.TSK',lock)
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);(out/'generated').mkdir()
 (out/'generated/adapter_fixture.c').write_bytes((suite.D/'test_layer_native.c').read_bytes())
 bridge=(suite.N/'test_player.c').read_text().replace('"generated/test_layer_native.c"','"adapter_fixture.c"').replace('int main(int argc,char**argv)','int bridge_fixture_tests(int argc,char**argv)')
 (out/'generated/bridge_fixture.c').write_text(bridge)
 original=(suite.C/'test_common_player.c').read_text()
 # Original five lifecycle scenario bodies remain unchanged and separately run.
 (out/'test_common_player.c').write_text(original)
 fixture=original.replace('int main(int argc,char**argv)','int baseline_common_tests(int argc,char**argv)')
 changes={
  'first[39],steady[39]':'first[512],steady[512]',
  'start(100,1000);':'start(100,fixture_now);',
  'memcpy(data2.first,first,39);memcpy(data2.steady,first,39);data2.steady[36]=1;':'(void)first;fixture_size=make_stream(data2.first,fixture_case);memcpy(data2.steady,data2.first,fixture_size);',
  'data2.first,39,&data2.profile':'data2.first,fixture_size,&data2.profile',
  'data2.assets[i].steady_size=39;':'data2.assets[i].steady_size=fixture_size;if(fixture_case==3){data2.assets[i].steady=0;data2.assets[i].steady_size=0;}',
  'native.api.keyon=on2;now2=1000;':'native.api.keyon=on2;now2=fixture_now;'}
 for old,new in changes.items():
  if fixture.count(old)!=1:raise ValueError(('fixture boundary',old))
  fixture=fixture.replace(old,new)
 (out/'generated/common_fixture.c').write_text(fixture)
 flags=[*suite.FLAGS,'-fno-pie','-no-pie','-I',str(out)]
 # Select new header first; no layout/ABI changes, only new function declarations.
 flags[1:1]=['-I',str(P/'src')]
 sources=[P/'src'/p.name if p.name in ('common_player_v2.c','srwf_layer_native.c') else p for p in suite.SOURCES]
 objects=[];trace_objects=[]
 for i,p in enumerate(sources):
  obj=out/f'unit-{i}.o';subprocess.run(flags+['-c',str(p),'-o',str(obj)],env=suite.ENV,check=True);objects.append(obj)
  if p.name=='srwf_layer_native.c':
   obj=out/'adapter-traced.o';subprocess.run(flags+[f'-Dsln_{n}=real_sln_{n}'for n in ('on','off','control','cancel')]+['-c',str(p),'-o',str(obj)],env=suite.ENV,check=True)
  trace_objects.append(obj)
 baseline=out/'lifecycle';subprocess.run(flags+[str(out/'test_common_player.c'),*map(str,objects),'-o',str(baseline)],env=suite.ENV,check=True)
 lifecycle=[]
 for i in range(5):
  r=subprocess.run([str(baseline),str(suite.DRIVER),str(i)],env=suite.ENV,text=True,capture_output=True,check=True);lifecycle.append(r.stdout)
 exe=out/'callback';test=out/'test_callback.c';test.write_bytes((P/'test_callback.c').read_bytes())
 subprocess.run(flags+[str(test),*map(str,trace_objects),'-o',str(exe)],env=suite.ENV,check=True)
 cases=[]
 for i in range(12):
  results=[]
  for mode in range(2):
   r=subprocess.run([str(exe),str(suite.DRIVER),str(i),str(mode)],env=suite.ENV,text=True,capture_output=True)
   (out/f'case-{i}-{mode}.log').write_text(r.stdout+r.stderr)
   if r.returncode:raise RuntimeError((i,mode,r.returncode,r.stderr))
   results.append(r.stdout)
  comparable=lambda s:[x for x in s.splitlines()if not x.startswith('COUNTS')]
  if comparable(results[0])!=comparable(results[1]):raise ValueError(('differential',i))
  cases.append(dict(case=i,status='PASS',trace_sha256=hashlib.sha256('\n'.join(comparable(results[0])).encode()).hexdigest(),legacy_counts=results[0].splitlines()[-1],callback_counts=results[1].splitlines()[-1]))
 suite.verify_sources()
 report=dict(status='PASS_RECONSTRUCTED_CALLBACK_HOST',lifecycle=lifecycle,cases=cases,limits=['Reimplementation, not byte recovery of missing 92-file set.','ASan/UBSan host fixture; not MIPS cycle budget, game/IRQ/native entry or audio qualification.','Native callback stays 60 Hz; record14 high-frequency LFO remains unresolved.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
