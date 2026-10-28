#!/usr/bin/env python3
"""Execute the current private linked initializer, not a mock C substitute.
Uses the repository's small synthetic MIPS delay-slot model. No BIOS/emulator.
Requires already-built private/resident_candidate/build.json and FCORE.BIN.
"""
from pathlib import Path
import sys,json,struct,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_psf_resident_loader import Machine
r=Path(__file__).resolve().parent.parent/'private/resident_candidate';j=json.loads((r/'build.json').read_text());s=j['symbols'];b=(r/'FCORE.BIN').read_bytes();base=j['contract']['aux_base'];end=base+len(b)
assert hashlib.sha256(b).hexdigest()==j['contract']['aux_sha256'], 'build/payload concurrent mismatch'
m=Machine({base+i:struct.unpack_from('<I',b,i)[0]for i in range(0,len(b),4)},s['srwf_psf_init'])
for i,x in enumerate(b):m.put(base+i,x,1)
for i in range(s['__bss_start'],s['__bss_end']):m.put(i,0xa5,1)
for i in range(0x801f8000,0x80200000):m.put(i,0x5a,1)
for i in range(0x80150a00,0x80151400):m.put(i,(i*13)&255,1)
original=bytes(m.get(i,1)for i in range(0x80150a00,0x80151400))
m.r[29]=0x801fff00;m.r[31]=0x80002000;m.r[28]=0xdecafbad;regs=m.r[:];n=0
while m.pc!=0x80002000:
 try:m.step()
 except Exception as e:raise RuntimeError(f'PC={m.pc:08x} opcode={m.code.get(m.pc,0):08x}: {e}')from e
 n+=1
 if n>100000:raise RuntimeError('bounded step overrun')
assert m.r[2]==1 and not m.load_hazards
assert original==bytes(m.get(i,1)for i in range(0x80150a00,0x80151400))
assert all((s['__bss_start']<=a<s['__bss_end'])or(0x801f8000<=a<0x80200000)or a==s['active_owner']for a,_,_ in m.writes)
zeros=set()
for a,nw,v in m.writes:
 if v==0:zeros.update(range(a,a+nw))
assert all(a in zeros for a in range(s['__bss_start'],s['__bss_end']))
assert any(m.get(a)==0x53545031 for a in range(s['player'],s['epochs'],4))
assert m.get(s['observer'])==s['epochs'] and m.get(s['bound'])==0
assert m.get(s['shadow'])==0x80150a90 and m.get(s['shadow']+4)==0x80150fc0 and m.get(s['shadow']+8)==0x80150fa0
assert all(m.r[x]==regs[x]for x in [*range(16,24),28,29,30,31])
out=dict(status='actual linked init executed in self-authored synthetic MIPS model; NOT emulator/gameplay',payload_sha256=hashlib.sha256(b).hexdigest(),steps=n,return_value=m.r[2],bss_zero_coverage=s['__bss_end']-s['__bss_start'],voice_ram_unchanged=True,no_external_native_calls=True,observer_points_to_epochs=True,tick_unbound=True,callee_saved_and_gp_preserved=True,load_delay_hazards=m.load_hazards)
(r/'init_model_check.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

# Finite actual-linked entry -> scheduler -> native ABI boundary -> owned stop.
# Original game calls below are explicit stubs, not emulator/audio evidence.
irq=1;native_calls=[];pending=None;RETURN=0x80002000;OBS_RETURN=0x80002010
owner=1;vab=2;ctx=0x80145ea0;ctl=0x80145820
for a in range(ctl,0x80146000):m.put(a,0,1)
for a in range(0x801501f8,0x8015020c):m.put(a,0,1)
m.put(0x801501f8+4*owner,ctx);m.put(ctx+0x26,vab,1)
m.put(ctl+0x14e,vab,2);m.put(ctl+0x144,127,2);m.put(ctl+0x146,127,2)
for i in range(20):m.put(0x801a0008+i,m.get(s['trial.seq']+i,1),1)
for i in range(8):m.put(0x801a001c+i,m.get(s['trial.marker']+i,1),1)
# Real initialization already proved it doesn't write game records. Now set
# deterministic fake native engine state for a single allocated normal voice.
for a in range(0x80150a00,0x80151400):m.put(a,0,1)
voice=3;keyons=0

def ret(value=0):
 ra=m.r[31];m.r[2]=value&0xffffffff;m.pc=ra;m.next_pc=ra+4;m.pending_load=None

def execute(name,args=(),limit=6000000):
 global irq,pending,keyons
 m.pc=s[name];m.next_pc=m.pc+4;m.r[31]=RETURN
 for i,x in enumerate(args):m.r[4+i]=x
 count=0
 while m.pc!=RETURN:
  count+=1
  if count>limit:raise RuntimeError('bounded integration steps')
  if m.pc==0x8010f68c:
   old=irq;irq=0;native_calls.append('enter');ret(old)
  elif m.pc==0x8010f69c:irq=1;native_calls.append('exit');ret()
  elif m.pc==0x800fea48:
   assert irq==0
   args=tuple(m.r[4:8])+tuple(m.get(m.r[29]+x)for x in (16,20))
   assert args[:2]==(owner,vab) and args[4:]==(127,64),args
   assert m.get(ctx+0x17,1)==0 and m.get(ctx+0x60,2)==127
   pending=(m.r[31],args);m.r[4]=voice;m.r[31]=OBS_RETURN
   m.pc=s['srwf_native_alloc_observe'];m.next_pc=m.pc+4;native_calls.append(['keyon',args])
  elif m.pc==OBS_RETURN:
   ra,args=pending;pending=None;rr=0x80150a90+54*voice
   for off,value in [(16,args[0]),(24,args[1]),(20,args[2]),(14,args[3])]:m.put(rr+off,value,2)
   m.put(rr+29,1,1);m.put(0x80150a80,m.get(0x80150a80,2)|(1<<voice),2)
   m.r[31]=ra;keyons+=1;ret(1<<voice)
  elif m.pc==0x800fb898:
   assert m.r[4]==owner and irq==0;native_calls.append('original_owner_stop');ret()
  elif m.code.get(m.pc)==0x40026000: # exact MFC0 v0,SR in new native critical shim
   # Synthetic SR only: no exception controller is emulated here.
   assert m.pending_load is None
   m.pending_load=(2,0x401 if irq else 0);m.pc=m.next_pc;m.next_pc+=4
  elif (m.code.get(m.pc,0)>>26) in (34,38): # little-endian LWL/LWR pair
   w=m.code[m.pc];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;imm=w&65535;imm-=65536 if imm&32768 else 0
   if m.pending_load and m.pending_load[0]==rs:raise RuntimeError('unaligned base load hazard')
   address=(m.r[rs]+imm)&0xffffffff;shift=(address&3)*8;memory=m.get(address&~3)
   prior=m.pending_load[1] if m.pending_load and m.pending_load[0]==rt else m.r[rt]
   if op==34:
    shift=24-shift;value=(prior&((1<<shift)-1))|((memory<<shift)&0xffffffff)
   else:value=(prior&(~(0xffffffff>>shift)&0xffffffff))|(memory>>shift)
   if m.pending_load:m.r[m.pending_load[0]]=m.pending_load[1]
   m.pending_load=(rt,value);m.pc=m.next_pc;m.next_pc+=4
  elif (m.code.get(m.pc,0)&0xfc00003f)==25: # MULTU
   w=m.code[m.pc];rs=(w>>21)&31;rt=(w>>16)&31
   if m.pending_load and m.pending_load[0] in (rs,rt):raise RuntimeError('MULTU load hazard')
   product=m.r[rs]*m.r[rt];m.lo=product&0xffffffff;m.hi=(product>>32)&0xffffffff
   if m.pending_load:m.r[m.pending_load[0]]=m.pending_load[1];m.pending_load=None
   m.pc=m.next_pc;m.next_pc+=4
  elif (m.code.get(m.pc,0)>>26) in (42,46): # SWL/SWR
   w=m.code[m.pc];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;imm=w&65535;imm-=65536 if imm&32768 else 0
   if m.pending_load and m.pending_load[0] in (rs,rt):raise RuntimeError('unaligned store load hazard')
   a=(m.r[rs]+imm)&0xffffffff;n=a&3;word=m.r[rt]
   for byte in (range(n+1) if op==42 else range(n,4)):
    src=3-n+byte if op==42 else byte-n;v=(word>>(src*8))&255;address=(a&~3)+byte
    m.put(address,v,1);m.writes.append((address,1,v))
   if m.pending_load:m.r[m.pending_load[0]]=m.pending_load[1];m.pending_load=None
   m.pc=m.next_pc;m.next_pc+=4
  elif (m.code.get(m.pc,0)&0xfc00003f) in (6,7): # SRLV/SRAV
   w=m.code[m.pc];rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;value=m.r[rt]
   if m.pending_load and m.pending_load[0] in (rs,rt):raise RuntimeError('shift load hazard')
   if (w&63)==7 and value&0x80000000:value-=0x100000000
   value=(value>>(m.r[rs]&31))&0xffffffff
   if m.pending_load:m.r[m.pending_load[0]]=m.pending_load[1];m.pending_load=None
   if rd:m.r[rd]=value
   m.pc=m.next_pc;m.next_pc+=4
  else:
   try:m.step()
   except Exception as e:raise RuntimeError(f'linked integration PC={m.pc:08x} op={m.code.get(m.pc,0):08x}: {e}')from e
 return count

play_steps=execute('srwf_psf_play',(owner,1,0))
assert m.get(s['bound'])==s['player'] and m.get(s['active_owner'])==owner and irq==1
assert m.get(s['trial_fault'])==0
# Preserve all foreign voice records/shadows; callbacks below allocate only3.
foreign={a:m.get(a,1) for v in range(24)if v!=voice for start,n in [(0x80150a90+54*v,54),(0x80150fc0+16*v,16)]for a in range(start,start+n)}
tick_steps=0
for _ in range(8):
 tick_steps+=execute('srwf_native_tick_dispatch')
 if keyons:break
assert keyons and m.get(s['trial_fault'])==0
assert all(m.get(a,1)==v for a,v in foreign.items())
assert m.get(0x80150fa0+voice,1)&0x35==0x35
assert 0<m.get(0x80150fc0+16*voice+4,2)<=0x3fff
m.put(0x80150a80,m.get(0x80150a80,2)|2,2);m.put(0x80151188,4,2)
stop_steps=execute('srwf_psf_stop',(owner,))
assert m.get(s['bound'])==0 and m.get(0x80150a90+54*voice+29,1)==0
assert m.get(0x80150a80,2)&2 and m.get(0x80151188,2)&4
assert all(m.get(a,1)==v for a,v in foreign.items())
assert not m.load_hazards
out['finite_linked_integration']=dict(play_steps=play_steps,tick_steps=tick_steps,stop_steps=stop_steps,keyon_calls=keyons,actual_observer_executed=True,o32_stack_velocity_pan_verified=True,foreign_records_shadows_unchanged=True,original_apis_stubbed=True)
(r/'init_model_check.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out['finite_linked_integration'],indent=2))
