"""Explicit current source-lock suite; never executes a historical stage verifier."""
from pathlib import Path
import hashlib,json,os,subprocess
from lock_id import SOURCE_LOCK_SHA256
P=Path(__file__).resolve().parent;ROOT=P.parents[3];A=P.parent
D=ROOT/'srwf-code-recovery/driver';C=A/'common-player-v2';N=A/'runtime_lfo_player';I=A/'immutable-bank-runtime';S=ROOT/'srwf-recovery/private/timer-layer-strict-policy';R=I
INCLUDES=[N,A/'runtime_lfo_native',A/'runtime_lfo',A/'runtime_lfo_bridge',A/'runtime_profile',A/'lfo',D,C,I,S,R]
NATIVE=[N/'srwf_layer_native.c',N/'srwf_layer_profile_native.c',N/'lfo_player.c',A/'runtime_lfo_native/srwf_native_voice.c',A/'runtime_lfo/lfo_runtime.c',A/'runtime_lfo/source_pitch.c',A/'runtime_lfo_bridge/source_metadata.c',A/'runtime_profile/layer_profile_v2.c',A/'lfo/scsp_lfo.c']+[D/f'srwf_{n}.c'for n in ['voice_lease','voice_shadow','owned_voice','release_tail','layer_profile','layer_stream','layer_clock','source_tempo']]
SOURCES=[C/'common_player_v2.c',I/'resident_bank.c',I/'layer_player.c',S/'layer_strict.c',R/'song_route.c',D/'srwf_score_stream.c',*NATIVE]
FLAGS=['cc','-std=c99','-O1','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-fsanitize=address,undefined','-fno-omit-frame-pointer']+sum([['-I',str(p)]for p in INCLUDES],[])
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',ASAN_OPTIONS='detect_leaks=0',UBSAN_OPTIONS='halt_on_error=1')
DRIVER=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def checked_path(path):
 if not isinstance(path,str)or Path(path).is_absolute()or '..'in Path(path).parts:raise ValueError('source lock path')
 p=(ROOT/path).resolve()
 if ROOT not in p.parents:raise ValueError('source path escaped')
 return p

def verify_sources():
 data=(P/'SOURCE_LOCK.json').read_bytes()
 if sha(data)!=SOURCE_LOCK_SHA256:raise ValueError('current source-lock identity changed')
 lock=json.loads(data)
 if lock['schema']!='srwf-common-current-source-lock-v1':raise ValueError('explicit current source-lock schema required')
 seen=set()
 for row in lock['sources']:
  p=checked_path(row['path'])
  if p in seen:raise ValueError('duplicate locked path')
  seen.add(p);b=p.read_bytes()
  if len(b)!=row['bytes']or sha(b)!=row['sha256']:raise ValueError('locked source changed: '+row['path'])
 return lock

def verify_original(name,lock):
 p=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'/name;b=p.read_bytes()
 if sha(b)!=lock['private_original_sha256'][name]:raise ValueError('original source revision: '+name)
 return b

def cache_inventory(folder):
 entries=list(folder.iterdir())
 if any(p.is_symlink()for p in entries):raise ValueError('cache symlink is not a resident file')
 return [dict(path=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in sorted(entries)if p.is_file()]

def verify_cache(lock):
 # Root is over the COMPLETE per-record filename/byte-count/SHA256 list, not
 # selected files or a parser-only check. Fixed report timestamps stay inputs.
 rows=[]
 for expected in lock['v4_cache_roots']:
  d=A/f"common-candidate-batch-v4/record-{expected['record']}"
  inventory=cache_inventory(d)
  if len(inventory)!=expected['file_count']or sha(canonical(inventory))!=expected['sha256']:raise ValueError('v4 cache changed: '+str(expected['record']))
  rows.append(dict(record=expected['record'],files=len(inventory)))
 return rows

def run_host(out,lock):
 verify_original('SDDRVS.TSK',lock);g=out/'host';(g/'generated').mkdir(parents=True)
 (g/'generated/adapter_fixture.c').write_bytes((D/'test_layer_native.c').read_bytes())
 source=(N/'test_player.c').read_text()
 for old,new in [('"generated/test_layer_native.c"','"adapter_fixture.c"'),('int main(int argc,char**argv)','int bridge_fixture_tests(int argc,char**argv)')]:
  if source.count(old)!=1:raise ValueError('fixture transform boundary changed')
  source=source.replace(old,new)
 (g/'generated/bridge_fixture.c').write_text(source)
 # Test body is byte-identical; relocation only lets its quoted generated/
 # include resolve to caller output rather than a frozen stage's directory.
 test=g/'test_common_player.c';test.write_bytes((C/'test_common_player.c').read_bytes());exe=g/'test_common_player'
 subprocess.run(FLAGS+[str(test),*[str(p)for p in SOURCES],'-o',str(exe)],env=ENV,check=True)
 rows=[]
 for i in range(5):
  r=subprocess.run([str(exe),str(DRIVER),str(i)],env=ENV,text=True,capture_output=True);row=dict(scenario=i,returncode=r.returncode,stdout=r.stdout,stderr=r.stderr);rows.append(row)
  if r.returncode:raise RuntimeError(row)
 if rows!=lock['golden']['host_scenarios']:raise ValueError('current host results differ from frozen production fixture')
 report=dict(status='PASS_INDEPENDENT_CURRENT_SOURCE_LOCK_HOST',scenarios=rows,production_and_fixture_body_unchanged=True,limits=['New source-lock orchestration; not success of historical full-manifest diagnostic entry.','ASan/UBSan; LeakSanitizer disabled for existing ptrace limitation.','No game, hardware timer, IRQ, SE contention or audio acceptance.']);save(out/'host.json',report);return report
