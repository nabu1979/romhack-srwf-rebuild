"""Compare diagnostic model with extracted approved local core (no downloads).
Creates private temporary C++ oracle; emits aggregate diagnostics, no PCM.
"""
import ctypes, hashlib, json, random, subprocess
from pathlib import Path
from scsp_loop_boundary import State,step
ROOT=Path(__file__).resolve().parents[1]
CORE=ROOT/'private/toolchain/ssfplay-a28e0d7/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc'
def main():
    raw=CORE.read_bytes(); text=raw.decode()
    if hashlib.sha256(raw).hexdigest()!='18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243':
        raise ValueError('unreviewed SCSP core revision')
    begin=text.index('  if(!s->InLoop)');end=text.index('\n }\n\n for(unsigned slot',begin)
    body=text[begin:end]
    out=ROOT/'private/scsp_loop_boundary';out.mkdir(exist_ok=True)
    src='''#include <stdint.h>
using uint16=uint16_t;
struct Slot { uint16 CurrentAddr,LoopStart,LoopEnd; bool InLoop,LoopSub,WFAllowAccess; unsigned LoopMode; };
extern "C" void oracle(unsigned *r) {
Slot v{(uint16)r[0],(uint16)r[4],(uint16)r[5],bool(r[2]),bool(r[3]),true,r[6]};Slot*s=&v;
'''+body+'''
uint32_t p=r[1],a=s->CurrentAddr;
uint16_t tmpa=s->LoopSub?~a:a;
uint32_t tmpp=s->LoopSub?~p:p;
r[8]=tmpa;r[9]=(uint16_t)(tmpa+1);r[10]=(tmpp>>8)&63;r[11]=s->WFAllowAccess;
if(s->WFAllowAccess){p+=r[7];a=(uint16_t)(a+(p>>14));p&=16383;}
r[0]=a;r[1]=p;r[2]=s->InLoop;r[3]=s->LoopSub;
}
'''
    (out/'oracle.cpp').write_text(src)
    subprocess.run(['g++','-std=c++11','-Wall','-Wextra','-Werror','-fPIC','-shared',str(out/'oracle.cpp'),'-o',str(out/'oracle.so')],check=True)
    lib=ctypes.CDLL(str(out/'oracle.so'));lib.oracle.argtypes=[ctypes.POINTER(ctypes.c_uint)]
    rng=random.Random(933);count=0
    for _ in range(20000):
        start,end=rng.choice([(0,0),(0,16329),(0,3),(1,3),(65535,65535),(rng.randrange(65536),rng.randrange(65536))])
        s=State(rng.randrange(65536),rng.randrange(16384),bool(rng.getrandbits(1)),bool(rng.getrandbits(1)))
        mode=rng.randrange(4);inc=rng.randrange(1<<24)
        expected,lookup=step(s,start,end,mode,inc)
        a=(ctypes.c_uint*12)(s.address,s.phase,s.in_loop,s.reverse,start,end,mode,inc)
        lib.oracle(a)
        assert list(a[:4])==[expected.address,expected.phase,expected.in_loop,expected.reverse]
        assert list(a[8:])==list(lookup);count+=1
    result={'scope':'address boundary only; extracted local emulator core not hardware proof; no FM/shortwave/EG', 'core_sha256':hashlib.sha256(raw).hexdigest(),'cases_exact':count}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    (ROOT/'manifests/scsp-loop-boundary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
