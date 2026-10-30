"""Isolated C arithmetic / lifecycle tests. No live state or hardware access."""
from pathlib import Path
import ctypes as C,json,random,hashlib
from physical_clock_bound import interval_lower_bound
P=Path(__file__).resolve().parent
lib=C.CDLL(str(P/'librr0_natural.so'))
U=C.c_uint32
class Identity(C.Structure):_fields_=[('epoch',C.c_uint64),('note',C.c_uint64),('session',U),('bank_generation',U),('sample_certificate',U),('voice',C.c_uint8)]
class Stamp(C.Structure):
 _fields_=[('domain',U),('count',C.c_uint16),('qualified',C.c_uint8),('source',C.c_uint8)]
 def __init__(self,domain=0,count=0,qualified=0,source=1):super().__init__(domain,count,qualified,source)
class Clock(C.Structure):_fields_=[('domain',U),('elapsed_lower',U),('previous',C.c_uint16),('valid',C.c_uint8),('source',C.c_uint8)]
class Gate(C.Structure):_fields_=[('identity',Identity),('clock',Clock),('serial',U),('flush_witness',U),('phase',C.c_uint8),('gate_requested',C.c_uint8),('poisoned',C.c_uint8)]
lib.rrn_interval_lower.argtypes=[C.c_uint16,C.c_uint16];lib.rrn_interval_lower.restype=U
lib.rrn_clock_begin.argtypes=[C.POINTER(Clock),Stamp]
lib.rrn_clock_observe.argtypes=[C.POINTER(Clock),Stamp];lib.rrn_clock_observe.restype=U
lib.rrn_init.argtypes=[C.POINTER(Gate)]
lib.rrn_begin.argtypes=[C.POINTER(Gate),Identity,C.POINTER(U)]
lib.rrn_post_flush.argtypes=[C.POINTER(Gate),U,Identity,C.c_int,U,U,U,Stamp]
lib.rrn_request_gate.argtypes=[C.POINTER(Gate),U,Identity,C.c_int]
lib.rrn_observe.argtypes=[C.POINTER(Gate),U,Identity,C.c_int,Stamp,U,U,U]
lib.rrn_force.argtypes=[C.POINTER(Gate),U,Identity,C.c_int]
lib.rrn_ack.argtypes=[C.POINTER(Gate),U,C.c_int]
count=0
for a in range(65536):
 for b in (0,1,2,3,65535,(a+5)&65535,(a+263)&65535):
  assert lib.rrn_interval_lower(a,b)==interval_lower_bound(a,b);count+=1
rng=random.Random(9384)
for _ in range(50000):
 a,b=rng.randrange(65536),rng.randrange(65536);assert lib.rrn_interval_lower(a,b)==interval_lower_bound(a,b);count+=1
assert lib.rrn_interval_lower(0,263)==730
# An observation difference4 gives5samples;5 gives8. No 735 assumption.
assert lib.rrn_interval_lower(0,4)==5 and lib.rrn_interval_lower(0,5)==8
c=Clock();lib.rrn_clock_begin(C.byref(c),Stamp(1,0,1))
assert lib.rrn_clock_observe(C.byref(c),Stamp(1,263,1))==730
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,526,1))==0
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,531,1))==8
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,800,0))==0 and not c.valid
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,900,1))==0
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,905,1))==8
c.elapsed_lower=0xfffffffe
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,910,1))==0xffffffff

def fixture(v=0,domain=1,qualified=1):
 g=Gate();t=Identity(3,2,1,4,5,v);serial=U();lib.rrn_init(C.byref(g));assert lib.rrn_begin(C.byref(g),t,C.byref(serial))==0
 return g,t,serial.value,Stamp(domain,100,qualified)
def post(g,t,s,stamp):return lib.rrn_post_flush(C.byref(g),s,t,1,1,0,0,stamp)
def obs(g,t,s,count,ex=0xffffff,on=0,off=0,owned=1,domain=1,qualified=1):return lib.rrn_observe(C.byref(g),s,t,owned,Stamp(domain,count,qualified),ex,on,off)
cases=0
for v in range(24):
 g,t,s,stamp=fixture(v)
 # Ancient ENDX and arbitrary elapsed cannot authorize before normal Flush.
 assert obs(g,t,s,50000)==0
 assert lib.rrn_request_gate(C.byref(g),s,t,1)==0
 snap=bytes(g);assert lib.rrn_post_flush(C.byref(g),s,t,1,0,0,0,stamp)==-1 and bytes(g)==snap
 for pending in((1<<v,0),(0,1<<v)):
  assert lib.rrn_post_flush(C.byref(g),s,t,1,1,*pending,stamp)==-1 and bytes(g)==snap
 assert post(g,t,s,stamp)==0
 assert obs(g,t,s,104)==0 # 5 physical lower-bound samples, not8
 assert obs(g,t,s,104)==0 # duplicate observation earns0
 assert obs(g,t,s,109,ex=0)==0 # completedwarmup but no ENDX
 assert obs(g,t,s,109,ex=0xffffff^(1<<v))==0 # foreign ENDX only
 assert obs(g,t,s,109)==1
 assert obs(g,t,s,200)==0 and lib.rrn_force(C.byref(g),s,t,1)==0 # exactlyone action
 assert lib.rrn_ack(C.byref(g),s,0)==0 and g.phase==4
 assert lib.rrn_ack(C.byref(g),s,0)==-1
 old=s;ss=U();assert lib.rrn_begin(C.byref(g),t,C.byref(ss))==0
 snap=bytes(g);assert obs(g,t,old,60000)==2 and bytes(g)==snap
 assert lib.rrn_post_flush(C.byref(g),ss.value,t,1,1,0,0,stamp)==-1 and bytes(g)==snap
 assert lib.rrn_post_flush(C.byref(g),ss.value,t,1,2,0,0,stamp)==0
 cases+=1
 # Same voice/note/session with different epoch cannot use old publication.
 g,t,s,stamp=fixture(v);post(g,t,s,stamp);assert lib.rrn_request_gate(C.byref(g),s,t,1)==0
 for field in('epoch','note','session','bank_generation','sample_certificate','voice'):
  other=Identity.from_buffer_copy(t);setattr(other,field,getattr(other,field)+1)
  snap=bytes(g);assert obs(g,other,s,60000)==2 and bytes(g)==snap
 assert obs(g,t,s,60000,owned=0)==2 and g.phase==5
 cases+=1
 # Guard changes resetcredit; unknown qualification cannot auto-release.
 g,t,s,stamp=fixture(v);post(g,t,s,stamp);lib.rrn_request_gate(C.byref(g),s,t,1)
 assert obs(g,t,s,60000,domain=2)==0
 assert obs(g,t,s,60005,domain=2,qualified=0)==0
 assert obs(g,t,s,60010,domain=2,qualified=1)==0
 assert obs(g,t,s,60015,domain=2)==1
 cases+=1
 # Native auto-release failure keeps held state and requires explicit force.
 g,t,s,stamp=fixture(v);post(g,t,s,stamp);lib.rrn_request_gate(C.byref(g),s,t,1)
 assert obs(g,t,s,105)==1 and lib.rrn_ack(C.byref(g),s,-1)==-1 and g.phase==6
 assert obs(g,t,s,50000)==-1
 assert lib.rrn_force(C.byref(g),s,t,1)==3
 assert lib.rrn_ack(C.byref(g),s,0)==0
 cases+=1
 # Explicit stop before Flush must still go through native ownership path.
 for after_flush in(False,True):
  g,t,s,stamp=fixture(v)
  if after_flush:post(g,t,s,stamp)
  assert lib.rrn_force(C.byref(g),s,t,1)==3
  assert lib.rrn_ack(C.byref(g),s,1)==0 and g.phase==5
  cases+=1
 # Foreign pending triggers do not prevent own completion, own trigger does.
 g,t,s,stamp=fixture(v);post(g,t,s,stamp);lib.rrn_request_gate(C.byref(g),s,t,1)
 assert obs(g,t,s,105,on=1<<((v+1)%24),off=1<<((v+1)%24))==1
 for on,off in((1<<v,0),(0,1<<v)):
  g,t,s,stamp=fixture(v);post(g,t,s,stamp);lib.rrn_request_gate(C.byref(g),s,t,1)
  assert obs(g,t,s,105,on=on,off=off)==-1 and g.phase==6
 cases+=1
# No gate request: natural silence alone does not alter score/gate ownership.
g,t,s,stamp=fixture();post(g,t,s,stamp);assert obs(g,t,s,105)==0
assert lib.rrn_request_gate(C.byref(g),s,t,1)==0 and obs(g,t,s,105)==1
# Serial exhaustion poisons rather than reusing an old publication.
g,t,s,stamp=fixture();g.phase=4;g.serial=0xffffffff;out=U()
assert lib.rrn_begin(C.byref(g),t,C.byref(out))==-1 and g.poisoned
timer2_cases=0
lib.rrn_timer2_lower.argtypes=[C.c_uint16,C.c_uint16];lib.rrn_timer2_lower.restype=U
assert lib.rrn_timer2_lower(100,868)==7 and lib.rrn_timer2_lower(100,869)==8
for initial in range(65536):
 for reset in(False,True):
  cpu_ticks=rng.randrange(3_000_000);carry=rng.randrange(8)
  increments=(cpu_ticks+carry)//8
  current=(rng.randrange(increments+1)if reset else initial+increments)&65535
  assert lib.rrn_timer2_lower(initial,current)<=cpu_ticks//768
  timer2_cases+=1
for v in range(24):
 g,t,s,_=fixture(v);assert post(g,t,s,Stamp(7,100,1,2))==0
 lib.rrn_request_gate(C.byref(g),s,t,1)
 assert lib.rrn_observe(C.byref(g),s,t,1,Stamp(7,869,1,2),1<<v,0,0)==1
 g,t,s,_=fixture(v);post(g,t,s,Stamp(7,65000,1,2));lib.rrn_request_gate(C.byref(g),s,t,1)
 # A wrap is discarded; next positive interval can still warm safely.
 assert lib.rrn_observe(C.byref(g),s,t,1,Stamp(7,100,1,2),1<<v,0,0)==0
 assert lib.rrn_observe(C.byref(g),s,t,1,Stamp(7,869,1,2),1<<v,0,0)==1
 # Switching source even under same numeric domain cannot reuse credit.
 c=Clock();lib.rrn_clock_begin(C.byref(c),Stamp(7,100,1,1));assert lib.rrn_clock_observe(C.byref(c),Stamp(7,869,1,2))==0
report=dict(timer2_fixedphase_wrap_reset_cases=timer2_cases,timer2_all_voice_natural_gate_cases=48,status='PASS_UNCONNECTED_C_CLOCK_AND_NATURAL_ENDX_MODEL',interval_equivalence_cases=count,lifecycle_case_groups=cases+2,voices=24,physical_audio_accepted=False,mmio_or_production_changes=False,timer1_requires_all_GPU_timing_writes_observed=True,timer2_requires_lease_epoch_not_max_gap=True,source_sha256={f:hashlib.sha256((P/f).read_bytes()).hexdigest()for f in('rr0_natural.c','rr0_natural.h','test_rr0_natural.py')},limits=['Synthetic externally supplied native ownership/Flush/ENDX statements, not an observer','No actual callback timing or hardware ENDX accepted','No runtime timer lease/post-Flush producer, native effective release or bank lifetime integration yet'])
(P/'rr0-natural-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
