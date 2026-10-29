"""Explicit original-input recovery: same frozen converter, fresh isolated cache.
No historical output, old compiled object or game/SSF core is a runtime input.
"""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,os,shutil,subprocess,sys,time
sys.dont_write_bytecode=True
from lock_id import SOURCE_LOCK_SHA256
P=Path(__file__).resolve().parent;ROOT=P.parents[4];REL=P.relative_to(ROOT)
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def safe_path(name):
 if not isinstance(name,str)or Path(name).is_absolute()or '..'in Path(name).parts:raise ValueError('source-lock path')
 p=(ROOT/name).resolve()
 if ROOT not in p.parents:raise ValueError('source-lock escape')
 return p

def verify():
 b=(P/'SOURCE_LOCK.json').read_bytes()
 if sha(b)!=SOURCE_LOCK_SHA256:raise ValueError('source-lock identity changed')
 lock=json.loads(b)
 if lock['schema']!='srwf-converter-current-source-lock-v1':raise ValueError('source-lock schema')
 seen=set()
 for row in lock['files']:
  p=safe_path(row['path']);b=p.read_bytes()
  if p in seen or len(b)!=row['bytes']or sha(b)!=row['sha256']:raise ValueError('source-lock content: '+row['path'])
  seen.add(p)
 return lock

def inventory(folder):
 entries=list(folder.iterdir())
 if any(p.is_symlink()or not p.is_file()for p in entries):raise ValueError('unexpected record entry type')
 return [dict(path=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in sorted(entries)]

def execute(out,jobs,lock):
 import numpy
 if numpy.__version__!=lock['numpy_version']:raise ValueError('tested numpy version required')
 originals={}
 gold=json.loads((P/'GOLDEN.json').read_text())
 for name,digest in gold['original_sha256'].items():
  b=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'/name).read_bytes()
  if sha(b)!=digest:raise ValueError('original revision: '+name)
  originals[name]=b
 # Only immutable source payload and original two files enter this workspace.
 work=out/'workspace';work.mkdir();copy_paths=[]
 for row in lock['files']:
  src=safe_path(row['path']);dst=work/row['path'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);copy_paths.append(row['path'])
 for name in ('SOURCE_LOCK.json','lock_id.py'):
  dst=work/REL/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P/name,dst);copy_paths.append(str(REL/name))
 source=work/'srwf-recovery/private/ss-recovered/inputs/ss-f/files';source.mkdir(parents=True)
 for name,b in originals.items():(source/name).write_bytes(b)
 forbidden=['srwf-recovery/private/toolchain','sfc-live-contract-20261009','srwf-recovery/private/rebuild-baseline','srwf-recovery/private/ps-original-recovery','srwf-recovery/private/astra-common-converter/common-candidate-batch-v3','srwf-recovery/private/astra-common-converter/common-candidate-batch-v4','srwf-recovery/private/timer-all65-drybuild']
 if any((work/x).exists()for x in forbidden):raise ValueError('isolated source workspace contained a prior private dependency')
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='',TMPDIR=str(out/'tmp'));(out/'tmp').mkdir();logs=out/'logs';logs.mkdir();start=time.monotonic()
 def command(args,log,cwd=work):
  with log.open('w')as f:subprocess.run(args,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 def sample(record):
  command([sys.executable,str(work/REL/'cache_worker.py'),'--record',str(record)],logs/f'sample-{record}.log')
  row=json.loads((work/f'srwf-recovery/private/timer-all65-drybuild/layer-{record}/cache-row.json').read_text());print(json.dumps(dict(stage='fresh_sample_cache',record=record,seconds=row['seconds'])),flush=True);return row
 with concurrent.futures.ThreadPoolExecutor(max_workers=jobs)as pool:rows=list(pool.map(sample,range(65)))
 cache=work/'srwf-recovery/private/timer-all65-drybuild';save(cache/'batch-report.json',dict(source_sha256=gold['original_sha256']['BGM.BIN'],records=rows,scope='Fresh original diagnostic sample conversion, not a reused historical cache'))
 a=work/'srwf-recovery/private/astra-common-converter';v4=a/'common-candidate-batch-v4'
 command([sys.executable,str(a/'common-batch-v4/run.py'),'--out',str(v4)],logs/'v4.log')
 batch=json.loads((v4/'batch-report.json').read_text());blocked=sorted(r['record']for r in batch['failures'])
 if batch['completed_registrations']!=65 or blocked!=gold['expected_vab_blocked']:raise ValueError('unexpected v4 batch rejection set')
 output=[];profiles=vabs=streams=files=notes=0
 sys.path.insert(0,str(work/'srwf-code-recovery/tools'));from layer_score import decode
 for row in gold['v4_records']:
  i=row['record'];folder=v4/f'record-{i}';items=inventory(folder)
  if len(items)!=row['file_count']or sha(canonical(items))!=row['sha256']:raise ValueError('full v4 record output changed: '+str(i))
  files+=len(items);profiles+=int((folder/'profile.c').exists());vabs+=int((folder/'staged.vh').exists());stream_profile=json.loads((folder/'stream-profile.json').read_text());count=0
  for phase in('first','steady'):
   f=folder/(phase+'.sfsc')
   if f.exists():
    _,events=decode(f.read_bytes(),profile=stream_profile);count+=sum(e['type']=='note'for e in events);streams+=1
  notes+=count;output.append(dict(record=i,files=len(items),notes=count,full_record_sha256=row['sha256']))
 if(profiles,vabs,notes)!=(65,51,268911):raise ValueError('candidate aggregate count')
 command([sys.executable,str(a/'rr0-gate-lowering/test_lowering.py'),'-v'],logs/'rr0-lowering-tests.log',a/'rr0-gate-lowering')
 command([sys.executable,str(a/'rr0-profile-candidate/test_rr0_profile.py'),'-v'],logs/'rr0-profile-tests.log',a/'rr0-profile-candidate')
 for row in lock['files']:
  if sha((work/row['path']).read_bytes())!=row['sha256']:raise ValueError('isolated source changed')
 for name,b in originals.items():
  if(source/name).read_bytes()!=b:raise ValueError('original was mutated')
 report=dict(status='PASS_ORIGINAL_ONLY_ALL65_V4_REGENERATION',source_lock_sha256=SOURCE_LOCK_SHA256,source_files=len(copy_paths),original_input_files=2,prior_cache_or_outputs_supplied=False,absent_initial_paths=forbidden,sample_conversion_passes=sum(r['stages']['sample_conversion']=='pass'for r in rows),sample_conversion_expected_rejections=[r['record']for r in rows if r['stages']['sample_conversion']!='pass'],registrations=65,profiles=profiles,staged_vabs=vabs,encoded_streams=streams,layer_notes=notes,full_record_files_identical=files,records=output,rr0_tests='original frozen lowering/profile tests passed',seconds=round(time.monotonic()-start,3),source_and_original_inputs_unchanged=True,limits=['Conditional candidate conversion, not game/media/timing/audio acceptance.','Record9 target callback735/displacement1470 and fastest-linear forced-stop remain explicit unmeasured conditions.','14 source DSP buses2/4 remain unstaged; bus1 EON approximation remains.','Original RR0 helper whole-manifest guard is retained unchanged, including its small finite historical evidence payload.'])
 save(out/'verification.json',report);return report

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--jobs',type=int,default=2);args=ap.parse_args();lock=verify();out=args.out.resolve()
 if out.exists():raise ValueError('fresh output required')
 if not 1<=args.jobs<=4:raise ValueError('jobs must be 1..4')
 out.mkdir(parents=True);result=execute(out,args.jobs,lock);verify();print(json.dumps({k:v for k,v in result.items()if k not in('records','absent_initial_paths')},indent=2))
if __name__=='__main__':main()
