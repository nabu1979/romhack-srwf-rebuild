"""Private-input regression and differential checks; no game assets published."""
from pathlib import Path
import ctypes as C
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest

P = Path(__file__).resolve().parent
ROOT = P.parents[3]
sys.path[:0] = [str(ROOT/'srwf-code-recovery/tools'),str(P)]
from common_envelope import timing_plan, source_transitions, _clock_pattern, _clocks_after
from ss_native_timing_fit import native_timing_plan as legacy_plan
from ss_reference_envelope import key_scale, advance
from ss_analysis_tones import inspect
from ss_analysis_sequences import parse_stream
from ss_layer_plan import plan_loop_carry
from ss_control_analysis import decode_layer
from ss_envelope_plan import source_pitch_register

BGM_HASH = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
DRIVER_HASH = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
CORE_BLOB = '874d938e2a471a33a90f3cf71a24fc9d87a096bf'


def catalogue():
    raw=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
    driver=(ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==BGM_HASH
    assert hashlib.sha256(driver).hexdigest()==DRIVER_HASH
    rows=[]
    for record in range(65):
        t,s,e,_=struct.unpack_from('>4I',raw,record*16)
        tone=raw[t:s];bank=inspect(tone)
        base=s+struct.unpack_from('>I',raw,s+2)[0]
        seq=parse_stream(raw,base+struct.unpack_from('>H',raw,base+4)[0],e)
        plans=plan_loop_carry(seq,bank);regions=plans['first']['regions']
        used=sorted({(n['region_id'],n['key']) for p in (plans['first'],plans['loop']) if p for n in p['notes']})
        for rid,key in used:
            r=regions[rid]
            env=decode_layer(tone[r['region_offset']:r['region_offset']+32])['envelope']
            pitch=source_pitch_register(driver,key,r['unity_key'],round(r['fine_tune_cents']*256/100),0)
            rows.append(dict(record=record,region=rid,key=key,env=env,pitch=pitch))
    return rows


class Tests(unittest.TestCase):
    def test_clock_pattern(self):
        # Every raw/scale, including rate saturation and clock wrap-period edges.
        count=0
        for raw in range(1,32):
            for scale in range(16):
                period,offsets=_clock_pattern(raw,scale)
                for start in (0,37,period-1,period,65535):
                    it=_clocks_after(raw,scale,start)
                    for _ in range(3):
                        nxt=next(it)
                        self.assertGreater(nxt,start)
                        self.assertNotEqual(advance(0,raw,scale,False,nxt),0)
                        self.assertTrue(all(advance(0,raw,scale,False,c)==0 for c in range(start+1,nxt)))
                        start=nxt;count+=1
        self.clock_count=count

    def test_edge_cases(self):
        self.assertEqual(source_transitions(31,31,10,10,0,0)['transition_attenuation'],8)
        self.assertEqual(source_transitions(31,25,7,31,0,1)['attack_complete_frame'],0)
        self.assertIsNone(source_transitions(0,1,1,1,1,0)['decay1_to_decay2_frame'])
        self.assertEqual(source_transitions(31,0,1,1,1,0)['terminal_phase'],'decay1_held')
        self.assertGreater(source_transitions(31,1,28,22,12,0)['decay1_duration_frames'],12*44100)
        env=dict(attack=31,decay1=13,decay2=4,release=18,decay_level=0,key_rate_scale=15,hold=False,loop_start_link=False)
        _,p=timing_plan(env,0)
        self.assertEqual(p['decay']['shift'],11)
        self.assertGreater(p['decay']['actual_transition_gain'],.999)
        for flag in ('hold','loop_start_link'):
            with self.assertRaises(ValueError):timing_plan(dict(env,**{flag:True}),0)


def original_oracle(cases):
    core=ROOT/'srwf-recovery/private/toolchain/ssfplay-a28e0d7/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc'
    data=core.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==CORE_BLOB
    text=data.decode();a=text.index('INLINE void SS_SCSP::RunEG(');b=text.index('\n//\n// Take care',a)
    preamble='''#include <algorithm>
#include <stdint.h>
using uint32=uint32_t;using int32=int32_t;
#define INLINE
#define SS_DBG(...)
enum {ENV_PHASE_ATTACK,ENV_PHASE_DECAY1,ENV_PHASE_DECAY2,ENV_PHASE_RELEASE};
struct Slot {uint32 EnvLevel,EnvPhase,EnvRates[4],DecayLevel;bool AttackLoopLink,InLoop;};
struct SS_SCSP {void RunEG(Slot*,unsigned,uint32,uint32);};
'''
    wrapper='''extern "C" int oracle(unsigned ar,unsigned d1,unsigned d2,unsigned rr,unsigned dl,unsigned scale,uint32_t start,uint32_t cap,uint32_t*out){
 Slot s={unsigned(ar+scale>=32?0:640),0,{ar,d1,d2,rr},dl,false,false}; SS_SCSP core;
 out[0]=s.EnvLevel==0?0:UINT32_MAX;out[1]=out[2]=UINT32_MAX;
 for(uint32_t i=1;i<=cap;i++){
  unsigned before=s.EnvPhase;uint32_t c=start+i;
  core.RunEG(&s,scale,c,(c^(c-1))&(c^1));
  if(s.EnvLevel==0&&out[0]==UINT32_MAX)out[0]=i;
  if(before==0&&s.EnvPhase==1)out[1]=i;
  if(before==1&&s.EnvPhase==2){out[2]=i;out[3]=s.EnvLevel;return 0;}
 }
 return -1;
}
'''
    comparisons=[]
    with tempfile.TemporaryDirectory(prefix='astra-envelope-',dir=P) as tmp:
        p=Path(tmp);(p/'oracle.cpp').write_text(preamble+text[a:b]+wrapper)
        subprocess.run(['g++','-shared','-fPIC','-O2',str(p/'oracle.cpp'),'-o',str(p/'oracle.so')],check=True)
        oracle=C.CDLL(str(p/'oracle.so')).oracle
        oracle.argtypes=[C.c_uint32]*8+[C.POINTER(C.c_uint32)];oracle.restype=C.c_int
        for args in sorted(cases):
            for offset in (0,37,1023,65535):
                expected=source_transitions(*args,offset)
                if expected['terminal_phase']!='decay2':continue
                out=(C.c_uint32*4)()
                end=expected['decay1_to_decay2_frame']
                assert oracle(*args,offset,end+1,out)==0,(args,offset)
                actual=list(out)
                target=[expected['attack_complete_frame'],expected['attack_to_decay1_frame'],end,expected['transition_attenuation']]
                assert actual==target,(args,offset,actual,target)
                comparisons.append(dict(fields=list(args),clock_offset=offset,oracle_frames=actual[:3],transition_attenuation=actual[3]))
    return comparisons


def main():
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():raise SystemExit(1)
    rows=catalogue();fits=[];cases=set();legacy=0;extended=0;failures=[]
    for row in rows:
        e=row['env'];pitch=row['pitch']
        try:
            targets,fit=timing_plan(e,pitch)
            if not e['decay1'] and not e['decay_level']:
                assert (targets,fit)==legacy_plan(e,pitch)
                legacy+=1
            else:
                extended+=1
                cases.add(tuple(e[k]for k in ('attack','decay1','decay2','release','decay_level'))+(key_scale(pitch,e['key_rate_scale']),))
                fits.append(dict(record=row['record'],region=row['region'],key=row['key'],source_pitch=pitch,source_envelope=e,targets=targets,fit=fit))
        except Exception as exc:
            failures.append(dict(record=row['record'],region=row['region'],key=row['key'],type=type(exc).__name__,error=str(exc)))
    assert {(x['record'],x['region'],x['key'],x['error']) for x in failures} == {(9,0,36,'infinite attack/release unsupported'),(9,9,60,'infinite attack/release unsupported')},failures
    # More varied high-rate/scale synthetic trajectories, separate from F input.
    synthetic={(ar,d1,5,12,dl,scale)for ar in (16,31)for d1 in (1,15,25,31)for dl in (0,1,2,31)for scale in (0,1,15)}
    comparisons=original_oracle(cases|synthetic)
    warnings={}
    for row in fits:
        for warning in row['fit']['structural_warnings']:
            warnings.setdefault(warning,[]).append((row['record'],row['region'],row['key']))
    report=dict(status='PASS_SOURCE_EQUIVALENCE_WITH_2_PRESERVED_LEGACY_REFUSALS_NOT_AUDIO_ACCEPTANCE',
                source_sha256=BGM_HASH,driver_sha256=DRIVER_HASH,core_blob=CORE_BLOB,
                unique_all65_used_region_keys=len(rows),legacy_exact_result_keys=legacy,legacy_refusal_parity_keys=len(failures),
                candidate_extended_region_keys=extended,
                candidate_extended_regions=len({(r['record'],r['region'])for r in fits}),
                candidate_extended_records=sorted({r['record']for r in fits}),
                source_oracle_cases=len(comparisons),source_oracle_frames=sum(c['oracle_frames'][2]for c in comparisons),
                source_oracle_comparisons=comparisons,
                new_candidate_fits=fits,failures=failures,
                structural_warnings={k:dict(region_keys=len(v),regions=sorted(set((r,i)for r,i,key in v)),records=sorted(set(r for r,i,key in v)))for k,v in warnings.items()},
                limits=['All target fits remain provisional; no quality threshold or auditory acceptance is asserted.',
                        'Native target sustain-level minimum prevents exact low-DL transition amplitude.',
                        'Only zero onset bend and explicit global phase zero are used for profile fitting; source transition oracle separately checks four phase offsets.',
                        'Source transitions are extracted pinned RunEG equivalence, not whole SCSP core audio or hardware.',
                        'Target phase timing uses existing diagnostic arithmetic with independently reset counters, not original PS core.',
                        'No sample waveform, VAB, playback patch, public upload, or media created.'])
    (P/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    summary={k:v for k,v in report.items()if k not in ('source_oracle_comparisons','new_candidate_fits')}
    (P/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
