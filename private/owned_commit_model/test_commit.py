import ctypes,pathlib,json,random,struct
from native_flush import Native
P=pathlib.Path(__file__).resolve().parent;lib=ctypes.CDLL(str(P/'probe.so'))
arrays={n:(ctypes.c_uint8*size).in_dll(lib,n)for n,size in [('records',1296),('shadow',384),('dirty',24),('kon',4),('kof',4)]};logs=(ctypes.c_uint32*256).in_dll(lib,'writes');cnt=ctypes.c_uint.in_dll(lib,'write_count')
addr={'records':0x80150a90,'shadow':0x80150fc0,'dirty':0x80150fa0,'kon':0x80150a80,'kof':0x80151188}
def put(n,o,v,size=2):
 for i in range(size):arrays[n][o+i]=(v>>(8*i))&255
def state():return {n:bytes(a) for n,a in arrays.items()}
def native(st):
 m=Native()
 for n,b in st.items():m.mem[(addr[n]&0x1fffffff):(addr[n]&0x1fffffff)+len(b)]=b
 return m
def io():return [(logs[2*i],2,logs[2*i+1])for i in range(cnt.value)]
def fields(ws,v):return [x for x in ws if 0x1f801c00+16*v<=x[0]<0x1f801c00+16*v+16]
report=[]
for v in [0,15,16,23]:
 for mask in range(64):
  if mask&~0x3d:continue
  assert lib.setup(v)==0
  foreign=(v+7)%24
  put('dirty',v,mask,1);put('dirty',foreign,0x35,1)
  for vv in [v,foreign]:
   for j in range(8):put('shadow',vv*16+j*2,0x100+j+vv)
  pending=(1<<v)|(1<<foreign);put('kon',0,pending,4);put('kof',0,pending,4)
  before=state();m=native(before);m.run();reference=fields(m.io,v)
  assert lib.live(0,0,0,0)==0
  after=state();writes=io();assert fields(writes,v)==reference,(v,mask,writes,reference)
  # All foreign RAM remains byte-exact, including masks awaiting normalFlush.
  for name in ['records','shadow']:assert after[name]==before[name]
  assert all(after['dirty'][i]==before['dirty'][i]for i in range(24)if i!=v)
  assert after['dirty'][v]==0
  for name in ['kon','kof']:assert int.from_bytes(after[name],'little')==(pending&~(1<<v))
  allowed={0x1f801c00+16*v+x for x in [0,2,4,6,8,10]}|{0x1f801d88+(2 if v>=16 else 0),0x1f801d8c+(2 if v>=16 else 0)}
  assert all(a in allowed for a,_,_ in writes)
  # Next original Flush commits foreign pending state, not own ADSR or KON.
  following=native(after);following.run();assert not fields(following.io,v)
  ownbit=1<<(v&15);onaddr=0x1f801d88+(2 if v>=16 else 0)
  assert all(not value&ownbit for a,_,value in following.io if a==onaddr)
  assert fields(following.io,foreign)==fields(m.io,foreign)
  report.append(dict(voice=v,dirty=mask,reference_fields=len(reference),next_native_flush_no_own_replay=True))
# Distinct on/off/absent trigger combinations, not only simultaneous masks.
trigger_cases=0
for v in [0,15,16,23]:
 for on in [False,True]:
  for off in [False,True]:
   assert lib.setup(v)==0;put('dirty',v,0,1)
   foreign=(v+7)%24;put('kon',0,(1<<foreign)|((1<<v)if on else 0),4);put('kof',0,(1<<foreign)|((1<<v)if off else 0),4)
   assert lib.live(0,0,0,0)==0
   half=2 if v>=16 else 0;bit=1<<(v&15)
   expected=([(0x1f801d8c+half,2,bit)]if off else [])+([(0x1f801d88+half,2,bit)]if on else [])
   assert io()==expected
   following=native(state());following.run()
   assert all(not value&bit for a,_,value in following.io if a in [0x1f801d88+half,0x1f801d8c+half])
   trigger_cases+=1
# Rejections must not perform even a partial memory/MMIO transaction.
rejected=[]
for mode in ['steal','cancel','new_session','owner_change','auto30','auto42','unknown_dirty','eon_change','noise_change']:
 assert lib.setup(0)==0;put('dirty',0,0x35,1)
 if mode in ['steal','cancel','new_session']:getattr(lib,mode)()
 elif mode=='owner_change':put('records',16,0x21)
 elif mode.startswith('auto'):put('records',int(mode[4:]),1)
 elif mode=='unknown_dirty':put('dirty',0,0x80,1)
 before=state();r=lib.live(1 if mode=='eon_change' else 0,0,1 if mode=='noise_change' else 0,0)
 assert r==-1 and state()==before and cnt.value==0,mode;rejected.append(mode)
# Released token survives own stop, but not reassignment/reset. Original stop
# clears live lease, so a captured post-stop epoch is required for final KOF.
for v in [0,16,23]:
 assert lib.setup(v)==0;put('dirty',v,5,1);put('kon',0,1<<v,4)
 assert lib.stop()==0;before=state();assert lib.release_commit()==0
 assert io()==[(0x1f801c00+16*v+4,2,0),(0x1f801c00+16*v,2,0),(0x1f801c00+16*v+2,2,0),(0x1f801d8c+(2 if v>=16 else 0),2,1<<(v&15))]
 assert int.from_bytes(state()['kof'],'little')==0
 assert lib.setup(v)==0;put('dirty',v,5,1);assert lib.stop()==0;lib.steal();before=state();assert lib.release_commit()==-1 and state()==before and cnt.value==0
out=dict(scope='Unconnected host C owned-commit candidate compared with original F Flush instruction model; synthetic RAM and fake SPU',live_cases=len(report),trigger_cases=trigger_cases,rejections=rejected,release_cases=6,source_executable_sha256='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d',foreign_state_preserved=True,next_native_flush_no_own_adsr_kon_repeat=True,limits=['No IRQ/timer/game installation','No new/change EON or noise mode support: rejects until committed mode known equal','Hardware trigger timing and short-note audibility unproven','Critical-section exclusion required, not established by host model','No claimed all-song compatibility'])
(P/'result.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
