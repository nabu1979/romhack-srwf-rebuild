"""Read-only native allocator counterfactual; private v003 RAM required. No audio emulation."""
import sys,json,struct
from pathlib import Path
import argparse
P=Path(__file__).resolve().parent.parent
a=argparse.ArgumentParser();a.add_argument('--ram',type=Path,required=True);args=a.parse_args()
from verify_psf_native_load import NativeMachine,RETURN
snap=args.ram.read_bytes()
assert len(snap)==8*1024*1024
def run(pair_only=False,priority_split=False,release_zero=False):
 m=NativeMachine();m.mem=bytearray(snap);m.pc=0x800ff238;m.next_pc=m.pc+4;m.r[31]=RETURN;m.r[4]=0;m.put(0x80151297,1 if priority_split else 0,1)
 if pair_only:m.put(0x8012d4fc,0xffffff ^ ((1<<13)|(1<<2)))
 if priority_split:
  for v in range(24):
   a=0x80150a90+54*v
   if m.get(a+29,1)==1:m.put(a+26,1,2)
 if release_zero:m.put(0x80150a90+54*2+6,0,2)
 before=[]
 for v in range(24):
  a=0x80150a90+54*v;before.append(dict(voice=v,state=m.get(a+29,1),eg=m.get(a+6,2),priority=m.get(a+26,2)))
 n=0
 while m.pc!=RETURN:
  m.step();n+=1
  assert n<10000
 v=m.r[2];return dict(release_zero=release_zero,pair_only=pair_only,priority_split=priority_split,selected=v,before=before[v],steps=n,load_hazards=m.load_hazards)
r=[run(),run(True),run(True,True),run(True,False,True)];assert r[0]['selected']==20;assert r[1]['selected']==13;assert r[2]['selected']==2;assert r[3]['selected']==2
print(json.dumps(r,indent=2))
