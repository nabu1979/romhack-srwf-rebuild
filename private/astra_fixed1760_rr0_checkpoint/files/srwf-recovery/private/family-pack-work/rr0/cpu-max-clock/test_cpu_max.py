"""Bounded read-only COUNT arithmetic tests; no emulator/MMIO/production access."""
from pathlib import Path
import ctypes as C, random, json, hashlib
P=Path(__file__).resolve().parent
lib=C.CDLL(str(P/'librr0_natural.so'));U=C.c_uint32
class Stamp(C.Structure):_fields_=[('domain',U),('count',C.c_uint16),('qualified',C.c_uint8),('source',C.c_uint8)]
class Clock(C.Structure):_fields_=[('domain',U),('elapsed_lower',U),('previous',C.c_uint16),('valid',C.c_uint8),('source',C.c_uint8)]
lib.rrn_timer2_cpu_max_lower.argtypes=[C.c_uint16,C.c_uint16];lib.rrn_timer2_cpu_max_lower.restype=U
lib.rrn_clock_begin.argtypes=[C.POINTER(Clock),Stamp]
lib.rrn_clock_observe.argtypes=[C.POINTER(Clock),Stamp];lib.rrn_clock_observe.restype=U
f=lib.rrn_timer2_cpu_max_lower
cases=0
# All previous counts against boundary, large positive, wrap and descending pairs.
for a in range(65536):
 for d in (-65535,-6145,-1,0,1,767,768,769,6143,6144,6145,65535,65536,65536+6145,3*65536+6145):
  b=(a+d)&65535
  assert f(a,b)==(max(b-a-1,0)//768)
  if d>=0:assert f(a,b)<=d//768
  cases+=1
assert f(100,6244)==7 and f(100,6245)==8
# /96 is unsafe if the unowned timer uses undivided CPU ticks: 769ticks<2 samples.
assert (769-1)//96==8 and f(0,769)==1
rng=random.Random(0x768100);intervals=0;observations=0
for _ in range(12000):
 counter=rng.randrange(65536);carry=rng.randrange(8);elapsed=0
 c=Clock();lib.rrn_clock_begin(C.byref(c),Stamp(1,counter,1,3))
 for _ in range(20):
  old=counter;dt=0
  # Any number of wraps, stops, rate switches, and nonpositive writes.
  for _ in range(rng.randrange(1,7)):
   ticks=rng.randrange(200000);dt+=ticks;rate=rng.choice((0,1,8))
   inc=ticks if rate==1 else ((ticks+carry)//8 if rate==8 else 0)
   if rate==8:carry=(ticks+carry)%8
   counter=(counter+inc)&65535
   if rng.randrange(4)==0:counter=rng.randrange(counter+1)
  elapsed+=dt
  assert f(old,counter)<=dt//768
  credit=lib.rrn_clock_observe(C.byref(c),Stamp(1,counter,1,3))
  assert credit<=elapsed//768
  intervals+=1;observations+=1
# No liveness inference from a stationary/decreasing counter, even after ENDX.
c=Clock();lib.rrn_clock_begin(C.byref(c),Stamp(1,65000,1,3))
for n in (0,0,0,0):assert lib.rrn_clock_observe(C.byref(c),Stamp(1,n,1,3))==0
# Requalification/source/domain transitions discard old credit, and saturation is safe.
assert lib.rrn_clock_observe(C.byref(c),Stamp(1,6145,1,3))==8
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,6200,1,3))==0
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,12345,0,3))==0
assert not c.valid
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,20000,1,3))==0
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,26145,1,3))==8
assert lib.rrn_clock_observe(C.byref(c),Stamp(2,30000,1,2))==0
lib.rrn_clock_begin(C.byref(c),Stamp(3,0,1,3));c.elapsed_lower=0xfffffffe
assert lib.rrn_clock_observe(C.byref(c),Stamp(3,6145,1,3))==0xffffffff
# Deliberately invalid domains: forward software writes or mismatched state can lie.
assert f(0,6145)==8 # Could happen in zero time if unqualified COUNT/state is changed.
class Identity(C.Structure):_fields_=[('epoch',C.c_uint64),('note',C.c_uint64),('session',U),('bank_generation',U),('sample_certificate',U),('voice',C.c_uint8)]
class Gate(C.Structure):_fields_=[('identity',Identity),('clock',Clock),('serial',U),('flush_witness',U),('phase',C.c_uint8),('gate_requested',C.c_uint8),('poisoned',C.c_uint8)]
lib.rrn_init.argtypes=[C.POINTER(Gate)]
lib.rrn_begin.argtypes=[C.POINTER(Gate),Identity,C.POINTER(U)]
lib.rrn_post_flush.argtypes=[C.POINTER(Gate),U,Identity,C.c_int,U,U,U,Stamp]
lib.rrn_request_gate.argtypes=[C.POINTER(Gate),U,Identity,C.c_int]
lib.rrn_observe.argtypes=[C.POINTER(Gate),U,Identity,C.c_int,Stamp,U,U,U]
lib.rrn_ack.argtypes=[C.POINTER(Gate),U,C.c_int]
gate_cases=0
for v in range(24):
 for wrapped in (False,True):
  g=Gate();ident=Identity(1,2,3,4,5,v);serial=U();lib.rrn_init(C.byref(g))
  assert lib.rrn_begin(C.byref(g),ident,C.byref(serial))==0
  assert lib.rrn_request_gate(C.byref(g),serial,ident,1)==0
  def observe(n,owned=1,ex=1<<v):return lib.rrn_observe(C.byref(g),serial,ident,owned,Stamp(1,n,1,3),ex,0,0)
  assert observe(60000)==0 # Exact normal Flush is still mandatory.
  initial=65000 if wrapped else 100
  assert lib.rrn_post_flush(C.byref(g),serial,ident,1,1,0,0,Stamp(1,initial,1,3))==0
  if wrapped:assert observe(100)==0
  assert observe(6244)==0 and g.clock.elapsed_lower==7
  assert observe(7013,ex=0)==0 and g.clock.elapsed_lower==8
  assert observe(7013)==1
  assert lib.rrn_ack(C.byref(g),serial,-1)==-1 and g.phase==6
  gate_cases+=1
r=dict(status='PASS_SCOPED_CPU_MAX_ARITHMETIC_NOT_RUNTIME_ACCEPTANCE',boundary_pair_cases=cases,all_voice_source3_natural_gate_cases=gate_cases,
 random_intervals=intervals,accumulated_observations=observations,seed='0x768100',
 counterexamples=['old /96 bound falsely warms 8 after 769 undivided ticks',
 'forward COUNT write or mismatched state 0->6145 falsely credits 8 with zero time',
 'stationary/reset-heavy timer can make safe natural completion wait forever'],
 model='counter increments no faster than one master tick; arbitrary downward writes and wraps; /1,/8,stop',
 source_sha256={n:hashlib.sha256((P/n).read_bytes()).hexdigest()for n in ('rr0_natural.c','rr0_natural.h','test_cpu_max.py')},
 physical_timing_accepted=False,media_or_production_changes=False)
(P/'cpu-max-tests.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
