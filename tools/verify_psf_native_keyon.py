"""Bounded original SeqOpen/volume/KeyOn plus actual resident allocator observer.
Initial native load uses verify_psf_native_load's explicit CD/SPU I/O stubs.
Subsequent sound functions execute original instructions, not fake API results.
No actual hardware audio or CPU-time claim is made. Outputs remain private.
"""
import contextlib,io,importlib.util,json,struct
from pathlib import Path
import verify_psf_native_load as a
r,m=a.run(True);base_step=m.step
j=json.loads((a.P/'private/title_trial_v003/extracted/build.json').read_text());symbols=j['symbols'];core=(a.P/'private/title_trial_v003/extracted/FCORE.BIN').read_bytes()
assert bytes(m.mem[0x200000:0x200000+symbols['__bss_start']-0x80200000])==core[:symbols['__bss_start']-0x80200000]
for i,w in enumerate(struct.iter_unpack('<I',core)):m.code[0x80200000+4*i]=w[0]
for address,old,new in j['contract']['patches']:
 if address in (0x800ff4c0,0x800ff4c4):
  assert m.code[address]==old;m.code[address]=new
assert m.get(symbols['observer'])==symbols['epochs']
before_epoch=m.get(symbols['epochs'])
from test_psf_resident_loader import signed

def step():
 w=m.code[m.pc];fn=w&63
 if w>>26==0 and fn in(17,19,25,26,27):
  rs=(w>>21)&31;rt=(w>>16)&31;x=m.r[rs];y=m.r[rt]
  assert not(m.pending_load and m.pending_load[0]in(rs,rt))
  if fn==17:m.hi=x
  elif fn==19:m.lo=x
  elif fn==25:
   product=x*y;m.lo=product&0xffffffff;m.hi=(product>>32)&0xffffffff
  else:
   if fn==26:x=signed(x);y=signed(y)
   assert y
   q=abs(x)//abs(y)*(1 if x*y>=0 else -1);m.lo=q&0xffffffff;m.hi=(x-q*y)&0xffffffff
  pc=m.pc;m.code[pc]=0
  try:base_step()
  finally:m.code[pc]=w
 else:base_step()
def execute(entry,args):
 m.pc=entry;m.next_pc=entry+4;m.r[29]=0x801ff000;m.r[31]=a.RETURN;m.pending_load=None
 for i,v in enumerate(args):
  if i<4:m.r[4+i]=v
  else:m.put(m.r[29]+16+4*(i-4),v)
 n=0
 while m.pc!=a.RETURN:
  n+=1
  if n>100000:raise AssertionError('bounds')
  try:step()
  except Exception as e:raise ValueError(f'PC{m.pc:08x} op{m.code.get(m.pc,0):08x}: {e}')from e
 return dict(steps=n,result=signed(m.r[2]))
report={'load':r,'open':execute(0x800f7918,[0x801a0008,1]),'volume':execute(0x800fbe08,[0,88,88]),'keyon':execute(0x800fea48,[0,1,23,34,127,64])}
assert report['open']['result']==0 and report['keyon']['result']==1
assert m.get(symbols['epochs'])==before_epoch+1 and m.get(symbols['epochs']+16,1)==1
assert symbols['srwf_native_alloc_observe'] in m.executed
report['observer']={'executed':True,'voice0_epoch_before':before_epoch,'voice0_epoch':m.get(symbols['epochs']),'voice0_active':m.get(symbols['epochs']+16,1)}
report.update(kon=hex(m.get(0x80150a80)),voice0management=bytes(m.mem[0x150a90:0x150a90+54]).hex(),voice0shadow=bytes(m.mem[0x150fc0:0x150fd0]).hex(),load_hazards=m.load_hazards)
print(json.dumps(report,indent=2));(a.P/'private/native_keyon_regression.json').write_text(json.dumps(report,indent=2))
