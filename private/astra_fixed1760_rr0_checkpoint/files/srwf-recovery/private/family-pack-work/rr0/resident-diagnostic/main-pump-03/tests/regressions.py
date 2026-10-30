"""MAIN idle ABI/RAM equivalence, then redirected existing18+39 regressions."""
from pathlib import Path
import hashlib
import json
import struct
import sys
P=Path(__file__).resolve().parent;D=P.parents[1]
sys.path.insert(0,str(P));import test_main_pump as h
t=h.t


def idle(base):
 rows=[]
 for align in(0,4):
  a=base.cold_preplay.clone();b=a.clone();h.r.ingress_fixture(a);h.r.ingress_fixture(b)
  for address in(0x80054308,0x8005430c):
   b.code[address]=struct.unpack_from('<I',b.original,address-0x80010000+2048)[0]
  counts=[0,0]
  def hook(i):
   def observed(q):counts[i]+=1;q.step()
   return observed
  for i,q in enumerate((a,b)):
   q.hooks[0x80054310]=hook(i)
   q.hi=0x13579bdf;q.lo=0x2468ace0
   q.call(0x80054308,(0x11223344,0x55667788,0x33445566,0x778899aa),align=align)
  assert counts==[1,1],counts
  assert (a.r[2],a.r[3],a.hi,a.lo,a.irq)==(b.r[2],b.r[3],b.hi,b.lo,b.irq)
  assert a.r[16:24]==b.r[16:24] and a.r[28:31]==b.r[28:31]
  # Entire native/model RAM except caller stacks and intentionally new counters.
  ar=bytearray(a.ram);br=bytearray(b.ram)
  for q in(ar,br):
   q[0x7f0000:]=bytes(0x10000)
   off=a.sy['rmp_diagnostics']-0x80000000;q[off:off+24]=bytes(24)
  assert ar==br
  rows.append(dict(sp_mod8=align,native_body_entries=counts,return_v0=a.r[2],return_v1=a.r[3],
                   hi=a.hi,lo=a.lo,irq=a.irq,native_RAM_sha256=hashlib.sha256(ar).hexdigest(),
                   pumped_instructions=a.calls[-1]['instructions'],original_instructions=b.calls[-1]['instructions']))
 return rows


def run(base,out):
 rows=idle(base)
 result=dict(status='PASS_MAIN_IDLE_NATIVE_BODY_ONCE_ABI_HILO_RAM_EQUIVALENCE',cases=rows,
             resident_sha256=base.meta['resident_sha256'],script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Original control restores only MAIN entry2 words in a synthetic clone; no file/build changes. Native body executes once, no stubs.',
                     'RAM comparison excludes caller stacks and six intentionally new rmp diagnostic counters. Caller-saved registers beyond original return values are not ABI promises.'])
 (out/'idle-equivalence.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],rows,flush=True)
 old=D/'stop-failure-02/quiet-fix/tests'
 sys.path.insert(0,str(old))
 import quiet_cases as c
 import ui_fade_completion as u
 target=out/'quiet18';target.mkdir(exist_ok=True)
 c.P=target;u.P=target
 result2=c.run(base)
 return result,result2
