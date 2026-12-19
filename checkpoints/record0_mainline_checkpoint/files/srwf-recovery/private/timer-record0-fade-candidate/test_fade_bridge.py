from pathlib import Path
import ast,json,hashlib
P=Path(__file__).resolve().parent
src=P/'test_linked.py';t=ast.parse(src.read_text());ns={};exec(compile(ast.Module(body=t.body[:next(i for i,n in enumerate(t.body) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='m' for x in n.targets))],type_ignores=[]),str(src),'exec'),ns)
Run=ns['Run'];sy=ns['sy'];b=ns['b'];CTX=0x80160000;STATUS=0x80161000
class Bridge(Run):
 def __init__(self,flags=0x20,vab=1,masterfail=False):
  super().__init__();self.log=[];self.masterfail=masterfail;self.r[28]=0x80145184
  self.put(STATUS+24,0);self.put(STATUS+24,1,1);self.put(STATUS+25,1,1)
  self.put(sy['custom_active'],1);self.put(sy['active_owner'],0);self.put(sy['active_vab'],1)
  self.put(0x801501f8,CTX);self.put(sy['native']+32,CTX);self.put(CTX+0x26,vab,1);self.put(CTX+0x98,flags)
 def step(self):
  if self.pc in [sy['lpr_status'],sy['lpr_master'],sy['lpr_set_bound'],sy['srwf_layer_tick_dispatch'],0x800fabe8]:
   pc=self.pc;args=self.r[4:6]
   if pc==sy['lpr_status']:self.r[2]=STATUS
   elif pc==0x800fabe8:
    assert args==[0,0];self.log.append(('ramp',*args));self.put(CTX+0x5c,96,2);self.put(CTX+0x5e,95,2);self.r[2]=0
   elif pc==sy['lpr_master']:self.log.append(('master',*args));self.r[2]=0xffffffff if self.masterfail else 0
   elif pc==sy['lpr_set_bound']:self.log.append(('bound',args[0]));self.put(STATUS+25,args[0],1);self.r[2]=0
   else:self.log.append(('tick',));self.r[2]=0
   self.pc=self.r[31];self.next_pc=self.pc+4;self.pending_load=None;return
  super().step()
cases=[]
for flags,vab,fail in [(0,1,False),(0x20,1,False),(0x21,1,False),(0x10,1,False),(0x40,1,False),(0x20,2,False),(0x20,1,True)]:
 m=Bridge(flags,vab,fail);steps,_=m.call('srwf_native_tick_dispatch')
 expected=[('tick',)] if flags==0 else ([('ramp',0,0),('master',96,95),('bound',0)] if fail else [('ramp',0,0),('master',96,95),('tick',)]) if flags==0x20 and vab==1 else [('bound',0)]
 assert m.log==expected,(m.log,expected);assert m.get(CTX+0x98)==flags
 cases.append(dict(flags=flags,vab=vab,master_failure=fail,steps=steps,log=m.log))
 # Every second dispatch repeats once, does not run native parser.
 if flags==0x20 and vab==1 and not fail:
  m.log=[];m.call('srwf_native_tick_dispatch');assert m.log==expected
r=dict(resident_sha256=hashlib.sha256(b).hexdigest(),cases=cases,scope='actual linked bridge, native ramp/master/clock callees mocked; call order/count/flags and fixed GP preserved; no audio claim')
(P/'fade-bridge-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
