"""Additional actual type5 MAIN command ABI/HI-LO equivalence control."""
from pathlib import Path
import hashlib
import json
import struct
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P));import test_main_pump as h


def run(base,out):
 rows=[]
 for align in(0,4):
  a=base.cold_preplay.clone();b=a.clone()
  for q in(a,b):
   h.r.ingress_fixture(q)
   assert q.call(h.r.QUEUE,(0x0501007f,),align=align)==1
  for address in(0x80054308,0x8005430c):
   b.code[address]=struct.unpack_from('<I',b.original,address-0x80010000+2048)[0]
  for q in(a,b):
   q.hi=0x13579bdf;q.lo=0x2468ace0
   q.call(0x80054308,align=align)
  assert (a.r[2],a.r[3],a.hi,a.lo,a.irq)==(b.r[2],b.r[3],b.hi,b.lo,b.irq)
  assert (a.hi,a.lo)!=(0x13579bdf,0x2468ace0), 'Original command must exercise HI/LO'
  ar=bytearray(a.ram);br=bytearray(b.ram)
  for data in(ar,br):
   data[0x7f0000:]=bytes(0x10000)
   off=a.sy['rmp_diagnostics']-0x80000000;data[off:off+24]=bytes(24)
  assert ar==br
  rows.append(dict(sp_mod8=align,hi=a.hi,lo=a.lo,return_v0=a.r[2],return_v1=a.r[3],
                   native_RAM_sha256=hashlib.sha256(ar).hexdigest(),native_flags=a.get(h.t.CTX+0x98),
                   bgm_state=a.get(h.r.C+0x14b,1),countdown=a.get(h.r.C+0xa,2)))
 report=dict(status='PASS_MAIN_ACTIVE_TYPE5_COMMAND_NATIVE_ABI_HILO_RAM_EQUIVALENCE',cases=rows,
             resident_sha256=base.meta['resident_sha256'],script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Synthetic cold native context; actual original queue/type5 and new entry wrapper. Control removes only2 MAIN hook words in its code dictionary.',
                     'No source/build/media changes or actual GUI/audio/timing/WCET claim. RAM comparison excludes only caller stacks and new24-byte diagnostic counters.'])
 (out/'active-equivalence.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],rows,flush=True)
 return report
