from pathlib import Path
import json,sys,subprocess
R=Path(__file__).resolve().parent;Q=R.parent;root=Q.parents[4];sys.path.insert(0,str(root/'srwf-recovery/private/astra-common-converter/common-current'));import suite
link=Q.parent/'candidate-stage/link-v6';out=R/'record10-catalog-test-v3';out.mkdir(exist_ok=False)
sources=[]
for p in suite.SOURCES:
 if p.name=='srwf_layer_native.c':p=root/'srwf-recovery/private/reconstruction-v5/src'/p.name
 elif p.name in ('lfo_player.c','layer_profile_v2.c'):p=Q/p.name
 elif p.name in ('resident_bank.c','common_player_v2.c'):p=R/p.name
 sources.append(p)
sources += [link/'assets.c',link/'effect-sidecar.c',link/'streams.S']+[link/f'profile-{i}.c' for i in (7,8,9,10,14,61)]
flags=suite.FLAGS[:1]+['-I',str(R),'-I',str(Q),'-I',str(root/'srwf-recovery/private/reconstruction-v5/src')]+suite.FLAGS[1:]+['-fno-pie','-no-pie']
wrap=['sov_apply_locked','srt_apply_locked','sln_on','sln_off','sln_control','sln_cancel']
exe=out/'catalog';subprocess.run(flags+[str(R/'test_record10_catalog.c'),*map(str,sources),*[f'-Wl,--wrap={x}'for x in wrap],'-o',str(exe)],env=suite.ENV,check=True)
rows=[]
for mode in (0,1):
 r=subprocess.run([str(exe),str(mode)],env=suite.ENV,text=True,capture_output=True);(out/f'mode{mode}.jsonl').write_text(r.stdout);(out/f'mode{mode}.stderr').write_text(r.stderr)
 if r.returncode:raise RuntimeError((mode,r.returncode,r.stderr))
 rows.append([json.loads(x)for x in r.stdout.splitlines()]);
need=lambda b,m:None if b else (_ for _ in ()).throw(ValueError(m))
need(all(len(r)==2 and r[-1]['status']=='PASS' for r in rows),'incomplete')
a,b=rows[0][0],rows[1][0];need({k:v for k,v in a.items() if k!='value_calls'}=={k:v for k,v in b.items() if k!='value_calls'},'callback/repeated mode differs')
(out/'results.json').write_text(json.dumps({'status':'PASS_RECORD10_EFFECT_POLICY_HOST_DIFFERENTIAL','row':b,'limits':['fake round-robin allocator, no SPU/audio','nominal sample clock only','single fresh first plus steady traversal with pause/resume and stop']},indent=2)+'\n');print((out/'results.json').read_text())
