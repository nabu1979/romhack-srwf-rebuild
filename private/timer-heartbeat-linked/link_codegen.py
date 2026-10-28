"""Uninstalled F-only one-shot timer heartbeat adapter generator.
Own assembly only; native instruction preimages are input, not embedded media.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from psf_resident_loader import Asm,R
BASE=0x8020B000; STATE=0x8020C800; END=0x8020D000
ENTER=0x80204640; EXIT=0x8010F69C; REGISTRAR=0x80102B5C
CALLBACK=0x8012DAF8; SOFTMASK=0x8012DB0C; INIT=0x8012DADC
ISTAT=0x1F801070; IMASK=0x1F801074; TIMER=0x1F801120
NAMES={v:k for k,v in R.items()}

def generate(hooks):
 a=Asm(BASE)
 def save():
  # 160-byte frame; preserve every changed GPR and HI/LO across BIOS/native calls.
  a.add('sp','sp',-160)
  for n in range(1,32):
   if n!=29:a.sw(NAMES[n],16+4*(n-1),'sp')
  a.emit((R['t0']<<11)|16,'mfhi t0');a.sw('t0',144,'sp')
  a.emit((R['t0']<<11)|18,'mflo t0');a.sw('t0',148,'sp')
 def restore():
  a.load('t0',144,'sp');a.emit((R['t0']<<21)|17,'mthi t0')
  a.load('t0',148,'sp');a.emit((R['t0']<<21)|19,'mtlo t0')
  for n in range(1,32):
   if n!=29:a.load(NAMES[n],16+4*(n-1),'sp')
  a.add('sp','sp',160)
 def loadabs(r,addr,width=4):a.li('t0',addr);a.load(r,0,'t0',width)
 def storeabs(r,addr):a.li('t0',addr);a.sw(r,0,'t0')
 def bitguard(addr):
  loadabs('t1',addr);a.i(12,'t1','t1',0x40,'andi');a.b(5,'t1','zero','arm_leave')
 a.label('start_wrapper')
 a.add('sp','sp',-24);a.sw('ra',16,'sp');a.call(0x800FA8B8)
 # Restore original caller RA before full save so all native outputs survive arm.
 a.load('ra',16,'sp');a.add('sp','sp',24);save();a.call('arm');restore();a.jr('ra')
 # Prologue hook adapters; input words must be validated by caller.
 for name,h in hooks.items():
  a.label(name);save()
  if name=='registrar_guard':
   a.li('t0',6);a.b(5,'a0','t0',name+'_skip')
  if name in ('config_guard','reset_guard'):
   a.i(12,'t0','a0',0xffff,'andi');a.li('t1',2);a.b(5,'t0','t1',name+'_skip')
  if name=='alternate_guard':
   # Original BEQ v0,zero selects alternate timer route; VBlank not stopped.
   a.b(5,'v0','zero',name+'_skip')
  a.li('t0',STATE);a.load('t1',24,'t0');a.b(5,'t1','zero',name+'_skip')
  a.call('stop')
  a.label(name+'_skip');restore()
  w0,w1=h['words'];pc=h['pc']
  if w0>>26 in (4,5):
   offset=w0&65535;offset=offset-65536 if offset&32768 else offset
   target=pc+4+offset*4
   a.fix.append((len(a.rows),name+'_taken','branch'));a.emit(w0&0xffff0000,'relocated native branch');a.emit(w1,'native delay')
   a.jump(pc+8);a.label(name+'_taken');a.jump(target)
  else:
   assert w0>>26 not in (1,2,3,6,7) and w1>>26 not in (1,2,3,4,5,6,7)
   a.emit(w0,'native displaced 0');a.emit(w1,'native displaced 1');a.jump(pc+8)
 a.label('arm');a.add('sp','sp',-24);a.sw('ra',16,'sp')
 a.call(ENTER);a.li('t1',1);a.b(5,'v0','t1','arm_return')
 a.li('t0',STATE);a.load('t1',20,'t0');a.b(5,'t1','zero','arm_leave')
 # Terminal attempted flag: repeat initializations do not retry a rejected trial.
 a.li('t1',1);a.sw('t1',20,'t0')
 for addr,value in ((0x8012EB64,0x8012EB44),(0x8012EB4C,0x80102F68),(0x8012EB68,ISTAT),(0x8012EB6C,IMASK)):
  loadabs('t1',addr);a.li('t2',value);a.b(5,'t1','t2','arm_leave')
 loadabs('t1',INIT,1);a.b(4,'t1','zero','arm_leave')
 loadabs('t1',0x8012D54C,1);a.li('t2',1);a.b(5,'t1','t2','arm_leave')
 for addr in (CALLBACK,):loadabs('t1',addr);a.b(5,'t1','zero','arm_leave')
 for addr in (SOFTMASK,IMASK,ISTAT):bitguard(addr)
 # Register first while CPU IRQ is excluded; reject before touching timer on failure.
 a.li('t0',STATE);a.li('t1',1);a.sw('t1',24,'t0')
 a.li('a0',6);a.addr('a1','heartbeat');a.call(REGISTRAR)
 a.li('t0',STATE);a.sw('zero',24,'t0')
 loadabs('t1',CALLBACK);a.addr('t2','heartbeat');a.b(5,'t1','t2','arm_failed')
 for addr in (SOFTMASK,IMASK):
  loadabs('t1',addr);a.i(12,'t1','t1',0x40,'andi');a.b(4,'t1','zero','arm_failed')
 # From here native API postconditions passed: explicit disposable timer configuration.
 a.li('t0',STATE);a.li('t1',1);a.sw('t1',28,'t0')
 a.li('t1',0x200);storeabs('t1',TIMER+4)
 a.li('t1',0x2100);storeabs('t1',TIMER+8);storeabs('zero',TIMER)
 a.li('t1',-65);a.li('t0',ISTAT);a.i(41,'t1','t0',0,'sh')
 a.li('t0',STATE);a.li('t1',1);a.sw('t1',4,'t0');a.sw('t1',8,'t0');a.sw('t1',0,'t0')
 a.li('t1',0x258);storeabs('t1',TIMER+4);a.jump('arm_leave')
 a.label('arm_failed');a.call('stop')
 a.label('arm_leave');a.call(EXIT)
 a.label('arm_return');a.load('ra',16,'sp');a.add('sp','sp',24);a.jr('ra')
 a.label('stop');a.add('sp','sp',-32);a.sw('ra',24,'sp');a.call(ENTER);a.sw('v0',16,'sp')
 a.li('t0',STATE);a.load('t1',20,'t0');a.b(4,'t1','zero','stop_leave')
 # terminal-state +20=2; no repeated hardware teardown after first stop
 a.li('t2',2);a.b(4,'t1','t2','stop_leave');a.sw('t2',20,'t0');a.sw('zero',0,'t0');a.sw('t2',4,'t0')
 # If registration failed before we owned callback, do not unregister a foreign callback.
 loadabs('t1',CALLBACK);a.addr('t2','heartbeat');a.b(5,'t1','t2','stop_leave')
 a.li('t0',STATE);a.load('t1',28,'t0');a.b(4,'t1','zero','stop_unregister')
 a.li('t1',0x200);storeabs('t1',TIMER+4)
 a.li('t1',-65);a.li('t0',ISTAT);a.i(41,'t1','t0',0,'sh')
 a.label('stop_unregister')
 a.li('t0',STATE);a.li('t1',1);a.sw('t1',24,'t0')
 a.li('a0',6);a.li('a1',0);a.call(REGISTRAR)
 a.li('t0',STATE);a.sw('zero',24,'t0')
 a.label('stop_leave');a.load('t1',16,'sp');a.li('t2',1);a.b(5,'t1','t2','stop_return');a.call(EXIT)
 a.label('stop_return');a.load('ra',24,'sp');a.add('sp','sp',32);a.jr('ra')
 a.label('heartbeat')
 a.add('sp','sp',-16)
 for r,o in [('t0',0),('t1',4),('t2',8)]:a.sw(r,o,'sp')
 a.li('t0',STATE);a.load('t1',0,'t0');a.li('t2',1);a.b(5,'t1','t2','hb_return')
 a.load('t1',4,'t0');a.load('t2',8,'t0');a.b(5,'t1','t2','hb_return')
 a.load('t1',12,'t0');a.b(5,'t1','zero','hb_return');a.li('t1',1);a.sw('t1',12,'t0')
 a.load('t1',16,'t0');a.li('t2',-1);a.b(4,'t1','t2','hb_done');a.add('t1','t1',1);a.sw('t1',16,'t0')
 a.label('hb_done');a.sw('zero',12,'t0')
 a.label('hb_return')
 for r,o in [('t0',0),('t1',4),('t2',8)]:a.load(r,o,'sp')
 a.add('sp','sp',16);a.jr('ra')
 blob=a.finish();assert BASE+len(blob)<=STATE
 return blob,a
