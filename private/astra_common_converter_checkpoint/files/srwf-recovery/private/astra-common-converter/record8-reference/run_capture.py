from pathlib import Path
import subprocess,time,json,resource,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parents[3];h=ROOT/'srwf-recovery/private/toolchain/ssfplay-a28e0d7/build/ssf_reference_harness'
assert hashlib.sha256(h.read_bytes()).hexdigest()=='00d9ef09d0a546406e080533f5a2ed1536f5075e0d1ab2af1a32bc67ef7c161e'
results=[]
def bounds():resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
for rec in (8,):
 q=P;cmd=[str(h),str(q/'initial_batches.ssf'),str(q/'reference-plan.bin'),str(P/f'record{rec}.wav'),str(P/f'record{rec}.json'),'120',str(P/f'record{rec}-registers.csv')];start=time.monotonic()
 with (P/f'record{rec}-capture.log').open('w')as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,preexec_fn=bounds)
 result=dict(record=rec,exit_code=r.returncode,elapsed_seconds=time.monotonic()-start,child_max_rss_kib_cumulative=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,command=cmd,vm_cap_bytes=2*1024**3);results.append(result);(P/'execution.json').write_text(json.dumps(results,indent=2)+'\n');print(result,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
