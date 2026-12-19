from pathlib import Path
import subprocess,hashlib,json,os,sys
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
D=ROOT/'srwf-code-recovery/driver';R=P.parent/'src';rows=[]
for san in (False,True):
 flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer']if san else ['-O2']
 binary=P/('test_bank_generations_sanitized'if san else 'test_bank_generations')
 subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',*flags,'-I',str(D),'-I',str(R),str(P/'test_bank_generations.c'),str(R/'rr0_natural.c'),'-o',str(binary)],check=True)
 result=json.loads(subprocess.check_output([str(binary)],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),text=True));result['sanitizers']=['address','undefined']if san else [];rows.append(result)
# Pinned target compile validates actual O32 ABI/opcodes separately from host.
sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'));from build_mips import FLAGS,suite
z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';locked=suite.verify_sources();assert suite.sha(z.read_bytes())==locked['zig_binary_sha256']
env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(P/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(P/'cache-local'))
obj=P/'rr0_bank_generations.o';subprocess.run([str(z),'cc',*FLAGS,'-I',str(D),'-I',str(R),'-c',str(P/'rr0_bank_generations.c'),'-o',str(obj)],check=True,env=env)
from mips import opcode_scan
paths=[P/'rr0_bank_generations.c',P/'rr0_bank_generations.h',P/'test_bank_generations.c',P/'run_tests.py',R/'rr0_natural.c']
report={'status':'PASS_HOST_SANITIZERS_AND_PINNED_MIPS_OBJECT','runs':rows,'mips_opcode_scan':opcode_scan(obj),'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths},'limits':['Synthetic MMIO, clock, exact native emit forwarding and native-free callback oracle','Not actual native application integration, core cycles, GUI or audio proof']}
(P/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
