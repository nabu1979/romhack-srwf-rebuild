"""Original fixed fade machine code, synthetic context/bank/voices only."""
from pathlib import Path
import ast,sys,struct,hashlib,json
ROOT=Path.cwd();D=ROOT/'srwf-recovery/private/timer-native-fade-audit'
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from test_psf_resident_loader import Machine,signed
source=ROOT/'srwf-recovery/private/timer-native-normal-path/verify_normal.py'
t=ast.parse(source.read_text());cl=next(n for n in t.body if isinstance(n,ast.ClassDef)and n.name=='Synthetic');ns={'Machine':Machine,'signed':signed};exec(compile(ast.Module(body=[cl],type_ignores=[]),str(source),'exec'),ns);Synthetic=ns['Synthetic']
raw=(ROOT/'srwf-code-recovery/private/inputs/ps-f/files/SLPS_017.27').read_bytes();assert hashlib.sha256(raw).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
code={a:struct.unpack_from('<I',raw,a-0x80010000+2048)[0]for a in range(0x800f6000,0x80101700,4)}
class Fade(Synthetic):
 def step(self):
  w=self.code[self.pc]
  if w>>26==0 and w&63==26:
   rs=w>>21&31;rt=w>>16&31;a,b=signed(self.r[rs]),signed(self.r[rt]);assert b
   assert not(self.pending_load and self.pending_load[0] in(rs,rt))
   q=abs(a)//abs(b)*(1 if(a>=0)==(b>=0)else -1);self.lo=q&0xffffffff;self.hi=(a-q*b)&0xffffffff
   if self.pending_load:self.r[self.pending_load[0]]=self.pending_load[1]
   self.pending_load=None;self.executed.append(self.pc);self.pc=self.next_pc;self.next_pc+=4
  else:super().step()
CTX=0x80304000;REC=0x80150a90;SHADOW=0x80150fc0;DIRTY=0x80150fa0

def fixture(left,right,delta,duration):
 m=Fade(code,0,[0]*32);H=0x80301000;PROG=0x80302000;TONE=0x80303000
 m.put(0x801501f8,CTX);m.put(CTX+0x26,1,1);m.put(CTX+0x98,0x20);m.put(CTX+0x48,delta&65535,2);m.put(CTX+0x9c,duration);m.put(CTX+0xa0,0);m.put(CTX+0x4a,0,2)
 for o,v in [(0x58,left),(0x5a,right),(0x5c,left),(0x5e,right),(0x60,127)]:m.put(CTX+o,v,2)
 # VAB1 / program4 normal synthetic bank; no game sample/table bytes.
 m.put(0x801512a9,1,1);m.put(0x80151272,128,2);m.put(0x801511ec,H);m.put(0x801511ac,PROG);m.put(0x80151234,TONE);m.put(H+18,128,2);m.put(H+24,127,1)
 for off,val in ((0,1),(1,127),(4,64),(8,0)):m.put(PROG+4*16+off,val,1)
 for off,val in ((0,1),(1,0),(2,127),(3,64),(4,60),(6,0),(7,127),(22,1)):m.put(TONE+off,val,1)
 m.put(0x80151284,4,1);m.put(0x8012d4fc,1<<3)
 for v,(owner,vab) in enumerate([(0,1),(7,1),(0,2),(0,1)]):
  for off,val in [(0,0),(8,127),(10,64),(12,0),(16,owner),(18,4),(20,4),(22,0),(24,vab)]:m.put(REC+v*54+off,val,2)
  m.put(REC+v*54+29,1,1)
  for off in range(0,16,2):m.put(SHADOW+v*16+off,0x2222+off,2)
  m.put(DIRTY+v,0x40,1)
 return m

def run(m):
 m.pc=0x800fabe8;m.next_pc=m.pc+4;m.pending_load=None;m.r[29]=0x803fff00;m.r[31]=0x80002000;m.r[4]=m.r[5]=0
 start=len(m.executed);nw=len(m.writes)
 while m.pc!=0x80002000:
  m.step();assert len(m.executed)-start<10000
 assert not m.load_hazards,m.load_hazards
 return m.writes[nw:]

def snapshot(m,base,n):return bytes(m.get(base+i,1)for i in range(n))
rows=[]
for left,right,delta,duration in [(127,127,-127,127),(100,70,-50,127),(4,9,-20,3),(20,30,90,7)]:
 m=fixture(left,right,delta,duration);foreign=[(snapshot(m,REC+v*54,54),snapshot(m,SHADOW+v*16,16),m.get(DIRTY+v,1))for v in range(1,4)]
 expected=[left,right];last=0;series=[]
 for step in range(1,duration+3):
  writes=run(m)
  if step<=duration:
   cumulative=abs(delta*step)//duration*(1 if delta>=0 else -1);change=cumulative-last;last=cumulative
   expected=[min(127,max(0,x+change))for x in expected]
  got=[m.get(CTX+0x5c,2),m.get(CTX+0x5e,2)];assert got==expected,(step,got,expected)
  assert m.get(CTX+0x98)==0x20 # Original completion clears0x10, not0x20.
  assert not any(0x1f801c00<=a<0x1f801e00 for a,_,_ in writes)
  assert not any(a in range(0x80150a80,0x80150a90)or a in range(0x80151188,0x8015118c)for a,_,_ in writes)
  assert all((snapshot(m,REC+v*54,54),snapshot(m,SHADOW+v*16,16),m.get(DIRTY+v,1))==foreign[v-1] for v in range(1,4))
  for a,n,_ in writes:
   if SHADOW<=a<SHADOW+64:assert a in (SHADOW,SHADOW+2)
   if DIRTY<=a<DIRTY+4:assert a==DIRTY
  series.append(got)
 assert m.get(DIRTY,1)==0x43
 rows.append(dict(initial=[left,right],delta=delta,duration=duration,calls=len(series),first=series[:3],last=series[-3:],flags=m.get(CTX+0x98),foreign_and_reserved_unchanged=True,owned_shadow_fields='left/right only',dirty_or=3,no_mmio_or_key_masks=True))
r={'status':'PASS','original_sha256':hashlib.sha256(raw).hexdigest(),'cases':rows,'scope':'Original800FABE8→80100868→80101628/80100DEC machine code, synthetic bank/records. No live audio, no lease ownership proof; native matching is owner+VAB+unreserved.'}
(D/'native-fade-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
