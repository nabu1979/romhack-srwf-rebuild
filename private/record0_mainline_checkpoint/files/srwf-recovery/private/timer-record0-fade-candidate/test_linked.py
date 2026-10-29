"""Actual linked route resident init/lookup; selected native boundaries trapped.
MIPS step implementation reused read-only by AST extraction, no old test runs.
"""
import sys,ast,json,struct,hashlib
from pathlib import Path
ROOT=Path.cwd();P=ROOT/'srwf-recovery/private/timer-record0-fade-candidate';sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from test_psf_resident_loader import Machine,words
source=ROOT/'srwf-recovery/private/timer-intent-resident/test_machine.py';tree=ast.parse(source.read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Probe');ns={'Machine':Machine};exec(compile(ast.Module(body=[cls],type_ignores=[]),str(source),'exec'),ns);Extended=ns['Probe']
b=(P/'candidate/FCORE.BIN').read_bytes();meta=json.loads((P/'candidate/build.json').read_text());sy=meta['symbols'];RET=0x80002000
class Run(Extended):
 def __init__(self):
  code={}
  for lo,hi in meta['contract']['code_ranges']:code.update(words(b[lo-0x80200000:hi-0x80200000],lo))
  Machine.__init__(self,code,sy['srwf_psf_init'],[0]*32)
  for i,x in enumerate(b):self.put(0x80200000+i,x,1)
 def step(self):
  if self.pc==sy["memset"]:assert self.r[6]<20000,("oversize memset",hex(self.r[31]),[hex(x) for x in self.r[4:7]])
  if self.pc in (sy["srwf_psf_enter_critical"],0x8010f69c,0x800fb898,0x800f72b4,0x800f9ea8,0x800f9e54,0x800fa064,0x800fbe08):
   self.r[2]=1 if self.pc==sy["srwf_psf_enter_critical"] else 0
   self.pc=self.r[31];self.next_pc=self.pc+4;self.pending_load=None;return
  super().step()
 def call(self,name,args=()):
  self.pc=sy[name];self.next_pc=self.pc+4;self.pending_load=None;self.r[29]=0x801ff000;self.r[31]=RET
  for i,a in enumerate(args):
   if i<4:self.r[4+i]=a
   else:self.put(self.r[29]+16+4*(i-4),a)
  saved={i:self.r[i]for i in list(range(16,24))+[28,30]};steps=0
  while self.pc!=RET:
   self.step();steps+=1;assert steps<12000000,(name,hex(self.pc))
  assert not self.load_hazards,self.load_hazards[:4]
  assert all(self.r[i]==v for i,v in saved.items()),(name,{i:(hex(v),hex(self.r[i]))for i,v in saved.items()if self.r[i]!=v})
  return steps,self.r[2]
m=Run();m.r[28]=0x80145184;steps,v=m.call('srwf_psf_init');assert v==1;assert m.get(sy['routes_ready'])==1
assert m.get(sy['record0_song']+12)==18934
marker=b'pQES'+bytes([0,0,0,1,0,96,7,161,32,4,2,0,255,47,0,0])+b'SFTR'+bytes([2,0,0,0xa7]);assert len(marker)==28
for i,x in enumerate(marker):m.put(0x801a0008+i,x,1)
a,v=m.call('sr_resolve',(sy['record0_bank'],0x801a0008,28,0x801fe000));assert v==1 and m.get(0x801fe000)==sy['record0_song']
m.put(0x801a0008+27,0,1);a2,v=m.call('sr_resolve',(sy['record0_bank'],0x801a0008,28,0x801fe004));assert v==0xffffffff
m.put(0x801a0008+20,0,1);a3,v=m.call('sr_resolve',(sy['record0_bank'],0x801a0008,28,0x801fe004));assert v==0
# Actual illegal-input guards after disabling redundant MIPS-II compiler trap emission.
for ppqn,tempo in [(0,400000),(23,400000),(961,400000),(480,0),(480,199999),(480,1500001)]:
 m.put(0x801fd000,955);m.put(0x801fd004,tempo)
 _,v=m.call('srwf_source_tempo_init',(0x801fd100,0x801fd000,1,ppqn,0,0,0));assert v==0xffffffff
# Actual layer start/master/bind and initial control dispatch; native critical/stop boundaries mocked.
for i,x in enumerate(marker):m.put(0x801a0008+i,x,1)

for i in range(256):m.put(0x80160000+i,0,1)
m.put(0x801501f8,0x80160000);m.put(0x80160026,0,1)
m.put(0x80145820+0x14e,0,2);m.put(0x80145820+0x144,127,2);m.put(0x80145820+0x146,127,2)
startsteps,_=m.call('srwf_psf_play',(0,1,0));assert m.get(sy['trial_fault'])==0
assert m.get(sy['active_owner'])==0
_,status=m.call('lpr_status');assert m.get(status+25,1)==1
_,v=m.call('srwf_native_tick_dispatch');assert m.get(status+4)==8 and m.get(status+27,1)==0
# Same-owner custom -> native and back: actual custom state, native APIs mocked.
m.put(0x801a0008+20,0,1)
_,v=m.call('srwf_psf_play',(0,1,0));assert m.get(status+25,1)==0 and m.get(sy['custom_active'])==0
_,v=m.call('srwf_psf_pause',(0,));_,v=m.call('srwf_psf_resume',(0,))
for i,x in enumerate(marker):m.put(0x801a0008+i,x,1)
restartsteps,_=m.call('srwf_psf_play',(0,1,0));assert m.get(status+25,1)==1 and m.get(sy['custom_active'])==1 and m.get(sy['trial_fault'])==0
_,v=m.call('srwf_psf_stop',(0,));assert m.get(status+25,1)==0
_,v=m.call('srwf_psf_close',(0,));assert m.get(sy['active_owner'])==0xffffffff
r={'resident_sha256':hashlib.sha256(b).hexdigest(),'actual_linked_init_pass':True,'init_steps':steps,'actual_linked_route_cases':3,'route_steps':[a,a2,a3],'audio_verified':False,'load_hazards':0,'actual_layer_start_steps':startsteps,'actual_restart_steps':restartsteps,'selected_native_selected':True,'fixed_native_gp_preserved_all_calls':'0x80145184','actual_start_initial8steps_stop_close':True,'scope':'Actual linked init/route/tempo input guards/layer start/master/first8 source control steps/stop/close. Critical/native stop boundaries mocked. Initial8steps have no native KeyOn; no audible/real-stack claim'};(P/'linked-test-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
