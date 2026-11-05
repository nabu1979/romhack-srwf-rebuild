#!/usr/bin/env python3
"""Authenticate Final prologue native calls and captured local-VM guards."""
import argparse,hashlib,json,re,struct,subprocess,sys
from pathlib import Path
from inspect_f_skip_state import read_state
from inspect_final_skip_contract import FINAL_SHA

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('exe','state','boot','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();repo=Path(__file__).resolve().parents[1];b=a.exe.read_bytes()
 if hashlib.sha256(b).hexdigest()!=FINAL_SHA:raise ValueError('Final EXE')
 if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
 checks={0x800f49d0:0x8f840368,0x800f49d8:0xac800a28,0x800f49dc:0x94423b5c,0x800f4a24:0xaf82035c,0x800f4a28:0x0c03d716,0x800f4a4c:0x0c03d58d,0x800f4a54:0x0c03d3fa,0x800f4a5c:0x0c03d4f6,0x800f4a64:0x0c03d5d5,0x800f4a68:0}
 for addr,word in checks.items():
  if struct.unpack_from('<I',b,addr-0x80010000+2048)[0]!=word:raise ValueError('native preimage '+hex(addr))
 a.out.mkdir();subprocess.run([sys.executable,str(repo/'tools/inspect_final_boot_probe.py'),'--state',str(a.state),'--boot',str(a.boot),'--out',str(a.out/'auth.json')],check=True)
 raw=a.state.read_bytes();_,ram=read_state(raw);w=lambda addr:struct.unpack_from('<I',ram,addr-0x80000000)[0]
 state=w(0x801479ec)
 if not 0x80000000<=state<=0x801ff000 or (w(0x80147900),w(state),w(state+0xa28),w(state+36),w(state+48))!=(0x80191f9e,8,0,0x8016a651,2):raise ValueError('live prologue owner/wait thread')
 mapping={0x80145410:0x80147900,0x80145614:0x801479e0,0x80145618:0x801479ec,0x8014563a:0x80153b5a,0x8014563c:0x80153b5c,0x80191abf:0x80191f9e,0x8016a40b:0x8016a651,0x800f104c:0x800f5c58,0x800f0ab0:0x800f5634,0x800f0464:0x800f4fe8,0x800f0854:0x800f53d8,0x800f0bd0:0x800f5754}
 translate=lambda s:re.sub(r'0x80[0-9a-fA-F]{6}',lambda m:hex(mapping.get(int(m[0],16),int(m[0],16))),s)
 source=translate((repo/'driver/skip/f_prologue.c').read_text());prefix='typedef unsigned int u32; typedef unsigned short u16;\n#define M(a,t) (*(volatile t *)(a))\nstatic u32 native_call(u32 a){return ((u32(*)(void))a)();}\n'
 production=prefix+source
 if (repo/'driver/final/prologue.c').read_text()!=production:raise ValueError('production source differs from authenticated adaptation')
 (a.out/'f_prologue.c').write_text(source);(a.out/'test.c').write_text(translate((repo/'driver/skip/test_f_prologue.c').read_text()))
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(a.out/'test.c'),'-o',str(a.out/'test')],check=True);subprocess.run([str(a.out/'test')],check=True)
 report=dict(exe_sha256=FINAL_SHA,source_sha256=hashlib.sha256(production.encode()).hexdigest(),state_sha256=hashlib.sha256(raw).hexdigest(),mapping={hex(k):hex(v)for k,v in mapping.items()},native_preimages={hex(k):hex(v)for k,v in checks.items()},owner='0x80191f9e',wait_thread='0x8016a651',host_tests_passed=True,limits=['Captured prologue owner and static native call contract; accelerated runtime remains to be tested.'])
 (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
