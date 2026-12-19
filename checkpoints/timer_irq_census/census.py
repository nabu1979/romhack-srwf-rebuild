"""Read-only bounded linear MIPS constant census; not a disassembler/CFG proof.
No hardware access. Original data bytes are not included in output.
"""
from pathlib import Path
import struct,hashlib,json,argparse
SHA='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
TARGETS={0x80102b5c:'generic IRQ table wrapper',0x80102bbc:'vblank callback wrapper',0x801032b0:'eight-slot callback registrar',0x80102f68:'eleven-slot IRQ registrar',0x8010f874:'root-counter count reset',0x8010f73c:'root-counter mode/target configuration',0x8010f7d8:'root-counter current count read',0x8010f810:'root-counter interrupt mask enable',0x8010f840:'root-counter interrupt mask disable'}
def hw(a):return a in (0x1f801070,0x1f801074) or 0x1f801100<=a<=0x1f80112b

def census(data):
 assert hashlib.sha256(data).hexdigest()==SHA
 load,size=struct.unpack_from('<II',data,24);words={load+i*4:struct.unpack_from('<I',data,2048+i*4)[0]for i in range(size//4)}
 regs=[None]*32;regs[0]=0; sources=[None]*32;rows=[];calls=[];literals=[];reset=0;pending_call=None
 for pc,w in words.items():
  if hw(w):literals.append(dict(address=hex(pc),pointer_value=hex(w)))
  if reset==1:
   if pending_call is not None:pending_call["arguments_after_delay"]={REG[r]:None if regs[r]is None else hex(regs[r])for r in range(4,8)};pending_call=None
   regs=[None]*32;regs[0]=0;sources=[None]*32
  if reset:reset-=1
  op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;imm=w&65535;si=imm-65536 if imm&32768 else imm;fn=w&63;sa=(w>>6)&31
  def setreg(r,v,origin=None):
   if r:regs[r]=None if v is None else v&0xffffffff;sources[r]=origin
  if op==15:setreg(rt,imm<<16)
  elif op in (8,9):setreg(rt,None if regs[rs]is None else regs[rs]+si,sources[rs])
  elif op==13:setreg(rt,None if regs[rs]is None else regs[rs]|imm,sources[rs])
  elif op==12:setreg(rt,None if regs[rs]is None else regs[rs]&imm,sources[rs])
  elif op==0 and fn in(32,33,34,35,36,37,38):
   x,y=regs[rs],regs[rt];v=None
   if x is not None and y is not None:v={32:lambda:x+y,33:lambda:x+y,34:lambda:x-y,35:lambda:x-y,36:lambda:x&y,37:lambda:x|y,38:lambda:x^y}[fn]()
   setreg(rd,v,sources[rs] or sources[rt])
  elif op==0 and fn in(0,2):setreg(rd,None if regs[rt]is None else (regs[rt]<<sa if fn==0 else regs[rt]>>sa),sources[rt])
  elif op in (32,33,35,36,37,40,41,43):
   address=None if regs[rs]is None else (regs[rs]+si)&0xffffffff
   if address is not None and hw(address):rows.append(dict(pc=hex(pc),operation={32:'lb',33:'lh',35:'lw',36:'lbu',37:'lhu',40:'sb',41:'sh',43:'sw'}[op],address=hex(address),value=None if op<40 or regs[rt]is None else hex(regs[rt]),base_origin=sources[rs]))
   if op<40:
    v=words.get(address) if op==35 else None
    # Initial-image pointer only; no claim mutable globals retain these values.
    if v is not None and hw(v):setreg(rt,v,'initial-image pointer at '+hex(address))
    else:setreg(rt,None)
  elif op==3:
   target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
   if target in TARGETS:calls.append(dict(pc=hex(pc),target=hex(target),label=TARGETS[target],arguments_before_delay={REG[r]:None if regs[r]is None else hex(regs[r])for r in range(4,8)},delay_slot_address=hex(pc+4)))
   if target in TARGETS:pending_call=calls[-1]
   reset=2
  elif op in(1,2,4,5,6,7) or (op==0 and fn in(8,9)):reset=2
  elif op==0:setreg(rd,None)
  elif op in(10,11,14):setreg(rt,None)
 return dict(scope='authenticated main executable, conservative straight-line constant candidates only; not reachable CFG or all overlay census',original_sha256=SHA,mmio_candidates=rows,direct_call_candidates=calls,initial_hardware_pointer_literals=literals,limitations=['Branches/calls reset abstract registers after delay slot; no CFG merge or argument ABI propagation.', 'File contains data mixed with code; candidates require local original-instruction review.', 'Initial image pointer values can change at runtime.', 'Computed, indirect, loaded-overlay and runtime-generated accesses can be missed.', 'No hardware registers read or written; no free-resource or runtime safety claim.'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('exe',type=Path);a.add_argument('--out',type=Path,required=True);a=a.parse_args();r=census(a.exe.read_bytes());a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
