"""Extract a pinned, already-approved local core oracle; never fetch/install it."""
from pathlib import Path
import hashlib, json, subprocess, sys, ctypes, random
P=Path(__file__).resolve().parent
ROOT=P.parents[3]
CORE=ROOT/'srwf-recovery/private/toolchain/ssfplay-a28e0d7/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc'
EXPECTED='18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(CORE)==EXPECTED
source=CORE.read_text()
start=source.index('INLINE uint8 SS_SCSP::GetALFO')
end=source.index('\n//\n//\n//',source.index('INLINE void SS_SCSP::RunLFO',start))
methods=source[start:end].replace('INLINE ','')
G=P/'generated';G.mkdir(exist_ok=True)
preamble='''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
extern "C" {
#include "../scsp_lfo.h"
}
typedef uint8_t uint8;typedef int8_t int8;typedef uint16_t uint16;typedef uint32_t uint32;
class SS_SCSP { public:
 struct Slot { uint8 ALFOWaveform, ALFOModLevel, PLFOWaveform, PLFOModLevel, LFOFreq, LFOCounter; uint16 FreqNum,LFOTimeCounter; bool LFOReset; };
 uint32 LFSR;uint8 GetALFO(Slot*);int GetPLFO(Slot*);void RunLFO(Slot*);
};
'''
harness=r'''
static unsigned rng=0x6a09e667;static unsigned random_u32(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
int main(){SS_SCSP core;SS_SCSP::Slot s={};slfo_config c={};unsigned long long pitch_cases=0,amp_cases=0,advance_cases=0,sample_cases=0;
 for(unsigned wave=0;wave<4;wave++)for(unsigned depth=0;depth<8;depth++)for(unsigned counter=0;counter<256;counter++){
  s.LFOCounter=counter;s.PLFOWaveform=wave;s.PLFOModLevel=depth;s.ALFOWaveform=wave;s.ALFOModLevel=depth;core.LFSR=counter;
  c.pitch_wave=wave;c.pitch_depth=depth;c.amp_wave=wave;c.amp_depth=depth;
  unsigned amp;assert(!slfo_amp(&c,counter,core.LFSR,&amp));assert(amp==core.GetALFO(&s));amp_cases++;
  for(unsigned fns=0;fns<2048;fns++){s.FreqNum=fns;int out;assert(!slfo_pitch_add(&c,counter,fns,core.LFSR,&out));assert(out==core.GetPLFO(&s));pitch_cases++;}
 }
 for(unsigned freq=0;freq<32;freq++)for(unsigned reset=0;reset<2;reset++)for(unsigned j=0;j<512;j++){
  s.LFOFreq=freq;s.LFOReset=reset;s.LFOCounter=random_u32()&255;s.LFOTimeCounter=(j%4==0?0:j%4==1?1:j%4==2?slfo_period(freq):random_u32()&65535);
  c.frequency=freq;c.reset=reset;slfo_state a={s.LFOCounter,s.LFOTimeCounter};unsigned n=j<5?j:random_u32()%8193;
  if(j==511)n=65536u+slfo_period(freq)*3u+1u;
  for(unsigned k=0;k<n;k++)core.RunLFO(&s);
  assert(!slfo_advance(&a,&c,n));assert(a.counter==s.LFOCounter&&a.timer==s.LFOTimeCounter);advance_cases++;
 }
 for(unsigned j=0;j<200000;j++){
  uint16_t word=random_u32(),pitch=random_u32();unsigned enabled=random_u32()&1;slfo_decode(word,&c);
  s.LFOFreq=c.frequency;s.LFOReset=c.reset;s.LFOCounter=random_u32()&255;s.LFOTimeCounter=random_u32()&65535;s.PLFOWaveform=c.pitch_wave;s.PLFOModLevel=enabled?c.pitch_depth:0;s.ALFOWaveform=c.amp_wave;s.ALFOModLevel=enabled?c.amp_depth:0;s.FreqNum=pitch&2047;core.LFSR=random_u32();slfo_state a={s.LFOCounter,s.LFOTimeCounter};slfo_values v;
  assert(!slfo_sample(&a,&c,pitch,core.LFSR,enabled,&v));int expected_pitch=core.GetPLFO(&s);unsigned expected_step=(((0x400^s.FreqNum)+expected_pitch)<<(((pitch>>11)&15)^8))>>4;core.RunLFO(&s);core.LFSR=(core.LFSR>>1)|(((core.LFSR>>5)^core.LFSR)&1)<<16;
  assert(v.pitch_add==expected_pitch&&v.amp_attenuation==core.GetALFO(&s)&&v.source_step_q14==expected_step);assert(a.counter==s.LFOCounter&&a.timer==s.LFOTimeCounter);sample_cases++;
 }
 {slfo_state a={17,3},before=a;slfo_config bad={32,0,0,0,0,0};assert(slfo_advance(&a,&bad,10)==-1&&a.counter==before.counter&&a.timer==before.timer);uint16_t p=999;assert(slfo_spu_pitch(0,1,1,&p)==1&&p==999);assert(slfo_spu_pitch(16384,1,1,&p)==0&&p==4096);assert(slfo_spu_pitch(65536,1,1,&p)==1&&p==4096);assert(slfo_spu_pitch(65532,1,1,&p)==0&&p==16383);}
 printf("{\"pitch_cases\":%llu,\"amp_cases\":%llu,\"advance_cases\":%llu,\"source_sample_cases\":%llu,\"mismatches\":0}\n",pitch_cases,amp_cases,advance_cases,sample_cases);
}
'''
(G/'oracle.cpp').write_text(preamble+methods+harness)
subprocess.run(['cc','-O2','-std=c99','-Wall','-Wextra','-Werror','-c',str(P/'scsp_lfo.c'),'-o',str(G/'scsp_lfo.o')],check=True)
subprocess.run(['c++','-O2','-std=c++11','-Wall','-Wextra','-Werror',str(G/'oracle.cpp'),str(G/'scsp_lfo.o'),'-o',str(G/'oracle')],check=True)
result=json.loads(subprocess.check_output([str(G/'oracle')],text=True))
# Sanitizer exercise, separately from the pinned oracle's signed shifts.
subprocess.run(['cc','-O1','-std=c99','-shared','-fPIC',str(P/'scsp_lfo.c'),'-o',str(G/'lfo.so')],check=True)
sys.path.insert(0,str(P));import scsp_lfo as py
lib=ctypes.CDLL(str(G/'lfo.so'))
class CConfig(ctypes.Structure):_fields_=[(k,ctypes.c_uint8)for k in ('frequency','pitch_wave','pitch_depth','amp_wave','amp_depth','reset')]
class CState(ctypes.Structure):_fields_=[('counter',ctypes.c_uint8),('timer',ctypes.c_uint16)]
class CValues(ctypes.Structure):_fields_=[('pitch_add',ctypes.c_int16),('amp_attenuation',ctypes.c_uint16),('source_step_q14',ctypes.c_uint32)]
lib.slfo_sample.argtypes=[ctypes.POINTER(CState),ctypes.POINTER(CConfig),ctypes.c_uint16,ctypes.c_uint32,ctypes.c_uint,ctypes.POINTER(CValues)]
lib.slfo_advance.argtypes=[ctypes.POINTER(CState),ctypes.POINTER(CConfig),ctypes.c_uint32]
lib.slfo_spu_pitch.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint16)]
rng=random.Random(0x1979)
for _ in range(20000):
 word=rng.randrange(65536);c=py.decode(word);s=py.State(rng.randrange(256),rng.randrange(65536));pitch=rng.randrange(65536);noise=rng.randrange(2**32);enabled=rng.randrange(2)
 expected,v=py.sample(s,c,pitch,noise,enabled);cs=CState(s.counter,s.timer);cc=CConfig(c.frequency,c.pitch_wave,c.pitch_depth,c.amp_wave,c.amp_depth,c.reset);cv=CValues()
 assert lib.slfo_sample(ctypes.byref(cs),ctypes.byref(cc),pitch,noise,enabled,ctypes.byref(cv))==0
 assert (cs.counter,cs.timer)==(expected.counter,expected.timer)
 assert (cv.pitch_add,cv.amp_attenuation,cv.source_step_q14)==(v['pitch_add'],v['amp_attenuation'],v['source_step_q14'])
 n=rng.randrange(2**32);expected=py.advance(expected,c,n)
 assert lib.slfo_advance(ctypes.byref(cs),ctypes.byref(cc),n)==0 and (cs.counter,cs.timer)==(expected.counter,expected.timer)
for _ in range(100000):
 step=rng.randrange(2**24);rn=rng.randrange(1,2**32);rd=rng.randrange(1,2**32);out=ctypes.c_uint16(999)
 try:expected=py.spu_pitch(step,rn,rd)
 except ValueError:
  assert lib.slfo_spu_pitch(step,rn,rd,ctypes.byref(out))==1 and out.value==999
 else:assert lib.slfo_spu_pitch(step,rn,rd,ctypes.byref(out))==0 and out.value==expected
result.update(python_c_cases=20000,rational_pitch_cases=100000,core_sha256=sha(CORE),core_commit='a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d',source_files={f:sha(P/f)for f in ('scsp_lfo.c','scsp_lfo.h','scsp_lfo.py','verify.py')},scope='Exact arithmetic/state agreement with pinned emulator LFO functions, not hardware measurements or PS audio acceptance',limitations=['Oscillator initial/slot state is caller-supplied, never inferred from note-on.','Target cadence, interpolation, ADPCM, voice allocation and DSP are not covered.','Noise arithmetic takes explicit global LFSR; no runtime noise history is inferred.'])
(P/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
