"""Focused independent byte-oracle tests for synthetic VM extension semantics.
Does not establish cycle timing, CPU exceptions or hardware correctness.
"""
from pathlib import Path
import json,struct,hashlib
from test_linked import VM,Counter
P=Path(__file__).resolve().parent
m=VM(P/'compact31');BASE=0x80600000;PC=0x80002000
rows=[]
def reset():
 m.r=[0]*32;m.pending_load=None;m.load_hazards=[];m.executed=Counter();m.writes=Counter();m.pc=PC;m.next_pc=PC+4;m.lo=m.hi=0
 m.ram[BASE-0x80000000:BASE-0x80000000+32]=bytes(range(32))
def emit(ws):
 m.code.update({PC+4*i:w for i,w in enumerate(ws)})
def ins(op,rs,rt,imm):return(op<<26)|(rs<<21)|(rt<<16)|(imm&65535)
for n in range(4):
 for order in ((34,38),(38,34)):
  reset();m.r[4]=BASE+n;m.r[5]=0xa1b2c3d4;want=int.from_bytes(bytes(range(n,n+4)),'little')
  emit([ins(op,4,5,3 if op==34 else 0)for op in order]+[0]);m.step();m.step();m.step()
  assert m.r[5]==want and not m.pending_load and not m.load_hazards,(n,order,hex(m.r[5]),hex(want))
  rows.append({'case':'unaligned_load_pair','offset':n,'order':order})
 for order in ((42,46),(46,42)):
  reset();m.r[4]=BASE+n;m.r[5]=0xa1b2c3d4
  expected=bytearray(range(32));expected[n:n+4]=b'\xd4\xc3\xb2\xa1'
  emit([ins(op,4,5,3 if op==42 else 0)for op in order]);m.step();m.step()
  assert m.bytes(BASE,32)==expected and not m.load_hazards;assert len(m.writes)>0
  rows.append({'case':'unaligned_store_pair','offset':n,'order':order})
# Individual partial loads must retain the nonloaded destination bytes; byte
# oracle intentionally does not use the implementation's shift/mask formula.
for n in range(4):
 for op in (34,38):
  reset();m.r[4]=BASE+n;m.r[5]=0xa1b2c3d4;expected=bytearray(b'\xd4\xc3\xb2\xa1')
  if op==34:expected[3-n:]=bytes(range(n+1))
  else:expected[:4-n]=bytes(range(n,4))
  emit([ins(op,4,5,0),0]);m.step();assert m.r[5]==0xa1b2c3d4;m.step()
  assert m.r[5]==int.from_bytes(expected,'little')
  rows.append({'case':'individual_partial_load','offset':n,'opcode':op})
# Partial-load result is unavailable to the immediately following ordinary read.
reset();m.r[4]=BASE+1;m.r[5]=0x87654321
emit([ins(38,4,5,0),(5<<21)|(6<<11)|33,0]);m.step();m.step();assert m.r[6]==0x87654321 and m.load_hazards==[(PC+4,5)]
rows.append({'case':'partial_load_delay_and_hazard'})
# Shift/HI-LO transfer and multiply/divide extension vectors.
for fn,a,b,lo,hi in [(25,0xffffffff,0xffffffff,1,0xfffffffe),(26,-7,3,-2,-1),(26,7,-3,-2,1),(26,-7,-3,2,-1),(27,0xffffffff,10,429496729,5)]:
 reset();m.r[4]=a&0xffffffff;m.r[5]=b&0xffffffff;emit([(4<<21)|(5<<16)|fn]);m.step();assert(m.lo,m.hi)==(lo&0xffffffff,hi&0xffffffff)
 rows.append({'case':'hilo_arithmetic','function':fn,'a':a,'b':b})
for fn in (6,7):
 reset();m.r[4]=7;m.r[5]=0x80000000;emit([(4<<21)|(5<<16)|(6<<11)|fn]);m.step();assert m.r[6]==(0xff000000 if fn==7 else 0x01000000)
 rows.append({'case':'variable_shift','function':fn})
reset();m.r[4]=0xfedcba98;emit([(4<<21)|17,(4<<21)|19]);m.step();m.step();assert m.hi==m.lo==0xfedcba98
rows.append({'case':'mthi_mtlo'})
for irq in (0,1):
 reset();m.irq=irq;emit([(16<<26)|(5<<16)|(12<<11),0]);m.step();assert m.r[5]==0;m.step();assert m.r[5]==(0x401 if irq else 0)
 rows.append({'case':'mfc0_status_delay','irq':irq})
reset()
try:m.put(BASE+1,0x12345678,4)
except AssertionError:pass
else:raise AssertionError('misaligned store accepted')
rows.append({'case':'misaligned_ordinary_store_rejected'})
r={'status':'PASS_FOCUSED_SYNTHETIC_VM_EXTENSION_BYTE_ORACLES','count':len(rows),'cases':rows,'model_sha256':hashlib.sha256((P/'test_linked.py').read_bytes()).hexdigest(),'review_limits':['Cycle timing, mul/div latency and architectural exceptions are not modeled.','COP0 status is deliberately limited to modeled IRQ bits used by the critical wrapper.','MIPS branch/load delay behavior uses the inherited Machine; these cases validate extension semantics, not a complete ISA conformance suite.']}
(P/'vm-extension-review.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],len(rows))
