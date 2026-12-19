"""Same MIPS-I production closure, independent source-lock build/evidence."""
from pathlib import Path
import os,struct,subprocess
from suite import ROOT,A,C,I,S,R,D,N,NATIVE,INCLUDES,ENV,sha,save

def opcode_scan(path):
 b=path.read_bytes()
 if b[:6]!=b'\x7fELF\x01\x01':raise ValueError('ELF32LE required')
 shoff=struct.unpack_from('<I',b,32)[0];size,count=struct.unpack_from('<2H',b,46);sections=[struct.unpack_from('<10I',b,shoff+i*size)for i in range(count)];functions={}
 for s in sections:
  if s[1]!=2:continue
  for off in range(s[4],s[4]+s[5],s[9]):
   _,value,n,info,_,index=struct.unpack_from('<3IBBH',b,off)
   if info&15==2 and n:functions.setdefault(index,[]).append((value,value+n))
 ops={2,3,4,5,6,7,8,9,10,11,12,13,14,15,32,33,34,35,36,37,38,40,41,42,43,46};fn={0,2,3,4,6,7,8,9,12,13,16,17,18,19,24,25,26,27,32,33,34,35,36,37,38,39,42,43}
 words=padding=0
 for index,s in enumerate(sections):
  if s[1]!=1 or not s[2]&4:continue
  if s[5]%4:raise ValueError('unaligned executable section')
  for relative in range(0,s[5],4):
   w=struct.unpack_from('<I',b,s[4]+relative)[0];op=w>>26;words+=1
   good=op in ops or op==0 and w&63 in fn or op==1 and(w>>16)&31 in(0,1,16,17)or op==16 and((w>>21)&31 in(0,4)or w==0x42000010)
   if not good:
    if w==0x04170001 and not any(lo<=relative<hi for lo,hi in functions.get(index,[])):padding+=1
    else:raise ValueError(('non-MIPS-I opcode',str(path),index,relative,hex(w)))
 return dict(executable_words=words,nonfunction_alignment_trap_words=padding)

def run_mips(out,lock,zig=None):
 g=out/'mips';g.mkdir();z=Path(zig)if zig else ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
 if sha(z.read_bytes())!=lock['zig_binary_sha256']:raise ValueError('explicit pinned Zig binary required')
 flags=['-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror']
 includes=[C,I,*INCLUDES[:7],S,R];inc=sum([['-I',str(p)]for p in includes],[])
 sources=[C/'common_player_v2.c',I/'resident_bank.c',I/'layer_player.c',I/'song_route.c',S/'layer_strict.c',D/'srwf_score_stream.c',*NATIVE,D/'srwf_freestanding.c']
 env=dict(ENV,ZIG_GLOBAL_CACHE_DIR=str(g/'zig-cache'),ZIG_LOCAL_CACHE_DIR=str(g/'zig-local-cache'));objects=[];rows=[]
 for i,p in enumerate(sources):
  obj=g/f'{i}-{p.stem}.o';subprocess.run([str(z),'cc',*flags,*inc,'-c',str(p),'-o',str(obj)],env=env,check=True)
  n=subprocess.check_output(['size',str(obj)],text=True).splitlines()[-1].split();u=subprocess.check_output(['nm','-u',str(obj)],text=True)
  rows.append(dict(source=str(p.relative_to(ROOT)),source_sha256=sha(p.read_bytes()),object=str(obj.relative_to(out)),object_sha256=sha(obj.read_bytes()),text=int(n[0]),data=int(n[1]),bss=int(n[2]),undefined=[x.split()[-1]for x in u.splitlines()],**opcode_scan(obj)));objects.append(obj)
 exports=set()
 for obj in objects:
  for line in subprocess.check_output(['nm','--defined-only',str(obj)],text=True).splitlines():
   f=line.split()
   if len(f)==3 and f[1].isupper():exports.add(f[2])
 missing=set(x for row in rows for x in row['undefined'])-exports
 if missing:raise ValueError(('external helpers',sorted(missing)))
 probe=g/'abi.c';probe.write_text('#include "common_player_v2.h"\nchar player[sizeof(struct lp2_player)];\nchar workspace[sizeof(struct lp2_workspace)];\nchar base_player[sizeof(struct lp_player)];\nchar base_workspace[sizeof(struct lp_workspace)];\nchar bridge[sizeof(struct slp2_native)];\nchar pool[sizeof(struct slr_pool)];\n')
 obj=g/'abi.o';subprocess.run([str(z),'cc',*flags,*inc,'-c',str(probe),'-o',str(obj)],env=env,check=True)
 abi={f[3]:int(f[1],16)for line in subprocess.check_output(['nm','-S',str(obj)],text=True).splitlines()if len(f:=line.split())==4}
 measured=dict(text=sum(r['text']for r in rows),data=sum(r['data']for r in rows),bss=sum(r['bss']for r in rows),abi_bytes=abi)
 if measured!=lock['golden']['mips']:raise ValueError(('MIPS size/ABI differs',measured,lock['golden']['mips']))
 report=dict(status='PASS_INDEPENDENT_CURRENT_SOURCE_LOCK_MIPS_I',**measured,remaining_external_symbols=[],objects=rows,executable_words=sum(r['executable_words']for r in rows),nonfunction_alignment_trap_words=sum(r['nonfunction_alignment_trap_words']for r in rows),limits=['Same production C; new source-lock orchestrator, not historical full-manifest entry success.','Object opcode/size/closure checks only; no final game hook/link, delay-slot flow, cycle budget, IRQ or audio acceptance.']);save(out/'mips.json',report);return report
