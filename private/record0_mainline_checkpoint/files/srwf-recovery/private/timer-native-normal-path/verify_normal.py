"""Actual original KeyOn + unchanged snv_note_on, synthetic bank/VM state. No game
bank/sample bytes, live snapshot, dump/export or runtime patch. Metadata output.
"""
from pathlib import Path
import ctypes,hashlib,struct,sys,json,os
ROOT=Path(__file__).resolve().parents[3];P=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from test_psf_resident_loader import Machine,signed
raw=(ROOT/'srwf-code-recovery/private/inputs/ps-f/files/SLPS_017.27').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
code={a:struct.unpack_from('<I',raw,a-0x80010000+2048)[0] for a in range(0x800f6000,0x80101700,4)}
class Synthetic(Machine):
 def get(self,a,size=4):
  if a%size:raise ValueError('unaligned')
  return sum(self.memory.get(a+i,0)<<(8*i) for i in range(size))
 def step(self):
  w=self.code[self.pc];fn=w&63
  if w>>26==0 and fn in (6,7):
   rs=w>>21&31;rt=w>>16&31;rd=w>>11&31
   assert not(self.pending_load and self.pending_load[0] in(rs,rt))
   value=(signed(self.r[rt]) if fn==7 else self.r[rt])>>(self.r[rs]&31)
   if self.pending_load:self.r[self.pending_load[0]]=self.pending_load[1]
   self.pending_load=None
   if rd:self.r[rd]=value&0xffffffff
   self.executed.append(self.pc);self.pc=self.next_pc;self.next_pc+=4
  elif w>>26==0 and fn==25:
   rs=w>>21&31;rt=w>>16&31
   assert not(self.pending_load and self.pending_load[0] in(rs,rt))
   product=self.r[rs]*self.r[rt];self.lo=product&0xffffffff;self.hi=(product>>32)&0xffffffff
   if self.pending_load:self.r[self.pending_load[0]]=self.pending_load[1]
   self.pending_load=None;self.executed.append(self.pc);self.pc=self.next_pc;self.next_pc+=4
  else:super().step()
U8=ctypes.c_uint8;U64=ctypes.c_uint64
lib=ctypes.CDLL(os.environ.get('NORMAL_BRIDGE',str(P/'normal_bridge.so')))
ARRAYS=[(U8*1296)(),(U8*384)(),(U8*24)(),(U8*16)(),(U8*176)()]
for name in ('np_out','np_in'):getattr(lib,name).argtypes=[ctypes.POINTER(U8)]*5
CALL=ctypes.CFUNCTYPE(ctypes.c_int32,ctypes.c_void_p,*([ctypes.c_uint16]*6))
lib.np_init.argtypes=[CALL];lib.np_status.argtypes=[ctypes.POINTER(U64)]
m=Synthetic(code,0,[0]*32);CTX=0x80304000
H=0x80301000;PROG=0x80302000;TONE=0x80303000
m.put(0x801512a9,1,1);m.put(0x80151272,128,2);m.put(0x801511ec,H);m.put(0x801511ac,PROG);m.put(0x80151234,TONE);m.put(H+18,128,2)
for off,val in ((0,1),(1,127),(4,64),(8,0)):m.put(PROG+4*16+off,val,1)
m.put(PROG+12,0x1234,2)
for off,val in ((0,1),(1,0),(2,127),(3,64),(4,60),(5,0),(6,0),(7,127),(22,1)):m.put(TONE+off,val,1)
m.put(TONE+16,0x27ff,2);m.put(TONE+18,0xcfaa,2)
m.put(0x80150200,CTX);m.put(0x80151284,24,1);m.put(0x8012d4fc,0);m.put(0x8012cfdc,0x1f801c00)
for i in range(12):m.put(0x8012d92c+2*i,32768,2)
for i in range(128):m.put(0x8012d944+2*i,8192,2)
def pull():
 lib.np_out(*ARRAYS)
 for base,arr in zip((0x80150a90,0x80150fc0,0x80150fa0,None,CTX),ARRAYS):
  if base is not None:
   for i,x in enumerate(arr):m.put(base+i,x,1)
 for i,a in enumerate((0x80150a80,0x80151188,0x80150a84,0x80150a88)):m.put(a,int.from_bytes(bytes(ARRAYS[3][i*4:i*4+4]),'little'))
def push():
 for base,arr in zip((0x80150a90,0x80150fc0,0x80150fa0,None,CTX),ARRAYS):
  if base is not None:
   for i in range(len(arr)):arr[i]=m.get(base+i,1)
 for i,a in enumerate((0x80150a80,0x80151188,0x80150a84,0x80150a88)):
  for j in range(4):ARRAYS[3][i*4+j]=m.get(a+j,1)
 lib.np_in(*ARRAYS)
def execute(entry,args=(),observe=False):
 m.pc=entry;m.next_pc=entry+4;m.r[29]=0x803fff00;m.r[31]=0x80002000;m.pending_load=None
 for i,v in enumerate(args):
  if i<4:m.r[4+i]=v
  else:m.put(m.r[29]+16+4*(i-4),v)
 start=len(m.executed);writes=len(m.writes);observations=[]
 while m.pc!=0x80002000:
  assert len(m.executed)-start<20000
  if observe and m.pc==0x800ff4c0 and (m.r[11]&255)<24:
   v=m.r[11]&255;lib.np_observe(v);observations.append(v)
  m.step()
 assert not m.load_hazards,m.load_hazards
 return signed(m.r[2]),len(m.executed)-start,m.writes[writes:],observations
native=[];errors=[]
@CALL
def keyon(_,owner,vab,program,key,velocity,pan):
 try:
  pull();assert m.get(CTX+23,1)==0 and m.get(CTX+96,2)==127
  result,steps,writes,obs=execute(0x800fea48,(owner,vab,program,key,velocity,pan),True)
  assert not[(a,n,v) for a,n,v in writes if 0x1f801c00<=a<=0x1f801dff]
  native.append(dict(result=result,steps=steps,observed=obs,cache=m.get(0x80150a96,2),dirty=m.get(0x80150fa0,1),pitch=m.get(0x80150fc4,2)))
  push();return result
 except Exception as e:errors.append(repr(e));return -99
assert lib.np_init(keyon)==0
assert lib.np_on(1)==0,errors
status=(U64*9)();lib.np_status(status);assert list(status)[:5]==[2,1,1,0,1]
assert list(status)[5:]==[1,1,9,55]
pull();assert m.get(0x80150a96,2)==0x7fff and m.get(0x80150fa0,1)==0x3f
assert [m.get(0x80150fc0+i,2) for i in (0,2,4,8,10)]==[111,222,733,0x21ff,0xc432]
_,steps,writes,_=execute(0x800fdcc8);push()
mmio=[(hex(a),v) for a,n,v in writes if 0x1f801c00<=a<=0x1f801dff]
for a,v in ((0x1f801c00,111),(0x1f801c02,222),(0x1f801c04,733),(0x1f801c08,0x21ff),(0x1f801c0a,0xc432),(0x1f801d88,1)):assert(hex(a),v)in mmio
assert lib.np_apply(1)==0;pull();assert m.get(0x80150fa0,1)==5
_,_,refresh,_=execute(0x800fdcc8);push();assert not any(a in(0x1f801c08,0x1f801c0a)for a,_,_ in refresh)
assert lib.np_off(1)==0;pull();assert m.get(0x80151188,2)&1 and not(m.get(0x80150a80,2)&1)
_,_,offwrites,_=execute(0x800fdcc8);push();assert any(a==0x1f801d8c and v&1 for a,_,v in offwrites)
lib.np_status(status);assert status[0]==3 and not status[1] and not status[3]
assert lib.np_on(2)==0,errors;lib.np_status(status);assert status[0]==5 and status[2] and not status[3]
assert not errors
# Existing single-voice API must explicitly reject an actual multi-tone mask.
m.put(PROG+4*16,2,1)
for j in range(32):m.put(TONE+32+j,m.get(TONE+j,1),1)
assert lib.np_init(keyon)==0
multi_result=lib.np_on(1);lib.np_status(status);pull()
assert multi_result==-2 and status[3]==1 and status[1]==0 and status[0]==1
assert native[-1]['result']==3 and native[-1]['observed']==[0,1]
assert m.get(0x80150a80)&3==3
multi=dict(adapter_result=multi_result,native_mask=3,observed=native[-1]['observed'],fault=int(status[3]),software_claims=0,pending_native_mask=m.get(0x80150a80))
# Native allocator exhaustion is an existing explicit positive adapter status.
m.put(PROG+4*16,1,1);m.put(0x8012d4fc,0xffffff)
assert lib.np_init(keyon)==0
exhaustion=lib.np_on(1);lib.np_status(status)
assert exhaustion==1 and status[3]==0 and status[0]==0 and native[-1]['result']==-1
assert not errors
source_files=['srwf_native_voice.c','srwf_owned_voice.c','srwf_voice_lease.c','srwf_voice_shadow.c']
print(json.dumps(dict(conclusion='Unchanged v007 native-voice path accepts legitimate native cache7FFF/dirty3F and applies source overrides; no prototype guard repair needed in this path',original_keyon=native,first_claim_epoch=2,override=[111,222,733,0x21ff,0xc432],first_flush_steps=steps,first_flush_mmio=mmio,identical_adsr_refresh_has_no_adsr_write=True,native_off_then_retrigger_epoch=5,multi_tone_rejected=multi,allocator_exhaustion_status=exhaustion,source_sha256={n:hashlib.sha256((ROOT/'srwf-code-recovery/driver'/n).read_bytes()).hexdigest()for n in source_files},limits=['Original KeyOn/Flush instructions plus unchanged C driver in host callback model','Synthetic bank/VM, fake MMIO, critical wrapper host bookkeeping only','No claim of source timbre/audio equivalence, native runtime or multi-tone support']),indent=2))
