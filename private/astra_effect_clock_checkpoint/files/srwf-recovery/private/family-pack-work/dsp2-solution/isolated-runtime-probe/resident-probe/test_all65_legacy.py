"""All65 original-cache / current-source-lock callback differential runner.
Private generated descriptors and tables are local-only, never publication inputs.
"""
from pathlib import Path
import concurrent.futures
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
if not __debug__:raise RuntimeError('Assertion checks required; optimized Python is refused')
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
Q=R.parent
P=Q.parents[4]/'srwf-recovery/private/reconstruction-v5/catalog-tests'
STAGE=P.parent
A=STAGE.parent/'astra-common-converter'
sys.path.insert(0,str(A/'common-current'))
import suite
from catalog import section
sys.path.insert(0,str(STAGE))
from prepare_canonical_candidate import verify_candidate
CANDIDATE=STAGE/'canonical-candidate-v3'
CANDIDATE_SHA256='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'
CACHE=CANDIDATE/'cache'

def verify_descriptors(desc,lock):
 for i in range(65):
  if sha(desc/f'metadata-{i}.bin')!=lock['golden']['source_metadata_sha256'][i]:raise ValueError(('source metadata changed',i))
 for name in ('all65_assets.c','streams.S'):
  raw=(desc/name).read_bytes()
  if name=='streams.S':
   text=raw.decode().replace(str(CACHE),str(A/'common-candidate-batch-v4'))
   for i in range(65):text=text.replace(str(desc/f'metadata-{i}.bin'),str(A/f'runtime_lfo_bridge/generated/record-{i}.bin'))
   raw=text.replace(str(suite.ROOT),'/workspace/scratch/879b949cdddc').encode()
  if hashlib.sha256(raw).hexdigest()!=lock['golden']['descriptor_sha256'][name]:raise ValueError(('descriptor changed',name))

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,data):p.write_text(json.dumps(data,indent=2)+'\n')
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--out',type=Path,default=P/'generated')
 out=parser.parse_args().out.resolve()
 if Q not in out.parents:raise ValueError('Output must stay under isolated runtime probe')
 if out.exists():raise ValueError('Fresh generated/ required; keep prior results immutable')
 out.mkdir()
 started=time.monotonic()
 lock=suite.verify_sources()
 verify_candidate(CANDIDATE,CANDIDATE_SHA256)
 desc=CANDIDATE/'evidence/descriptors'
 verify_descriptors(desc,lock)
 proof={'status':'NEW_CANDIDATE_WITH_SAVED_DESCRIPTOR_GOLDEN_MATCH','candidate_manifest_sha256':CANDIDATE_SHA256,'historical_exact_recovery_passed':False,'source_metadata_golden_matches':65,'descriptor_golden_matches':2}
 build=out/'build';build.mkdir()
 assets=(desc/'all65_assets.c').read_text().replace('#include "layer_player.h"','#include "common_player_v2.h"')
 assets=assets.replace('struct slr_pool measured_lfo_pool;','').replace('uint8_t measured_bridge_state_capacity[2048];','')
 assets+='const struct sr_resident_entry catalog_entries[65] = {\n'+',\n'.join('{&technical_songs[%d],&technical_assets[%d],r%d_source_lfo,&measured_source_tables}'%(i,i,i)for i in range(65))+'\n};\n'
 (build/'assets.c').write_text(section(assets))
 assembly=(desc/'streams.S').read_text().replace('.section .rodata.source_streams,"a",@progbits','.section srconst,"a",@progbits')
 (build/'streams.S').write_text(assembly+'\n.section .note.GNU-stack,"",@progbits\n')
 sources=[STAGE/'src/common_player_v2.c' if p==suite.C/'common_player_v2.c' else STAGE/'src/srwf_layer_native.c' if p==suite.N/'srwf_layer_native.c' else p for p in suite.SOURCES]
 sources=[Q/p.name if p.name in ('lfo_player.c','layer_profile_v2.c') else R/p.name if p.name in ('resident_bank.c','common_player_v2.c') else p for p in sources]
 sources+=[build/'assets.c',build/'streams.S']
 for i in range(65):
  p=build/f'profile-{i}.c';p.write_text(section((CACHE/f'record-{i}/profile.c').read_text()));sources.append(p)
 authored=[P/'catalog_diff.c',P/'run.py',*sorted((STAGE/'src').glob('*'))]
 source_hashes={str(p):sha(p)for p in authored+sources}
 snapshot=out/'source-snapshot';snapshot.mkdir()
 for p in authored:(snapshot/p.name).write_bytes(p.read_bytes())
 flags=suite.FLAGS[:1]+['-I',str(R),'-I',str(Q),'-I',str(STAGE/'src')]+suite.FLAGS[1:]+['-fno-pie','-no-pie']
 objects=[build/f'unit-{i}.o'for i in range(len(sources))]
 def compile_unit(pair):
  src,obj=pair
  r=subprocess.run(flags+['-c',str(src),'-o',str(obj)],env=suite.ENV,text=True,capture_output=True)
  if r.returncode:raise RuntimeError({'source':str(src),'stderr':r.stderr})
  return r.stderr
 with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:
  warnings=list(pool.map(compile_unit,zip(sources,objects)))
 (out/'compile.log').write_text(''.join(warnings))
 exe=build/'catalog_diff'
 wrap=['sov_apply_locked','srt_apply_locked','sln_on','sln_off','sln_control','sln_cancel']
 subprocess.run(flags+[str(P/'catalog_diff.c'),*[str(x)for x in objects],*[f'-Wl,--wrap={x}'for x in wrap],'-o',str(exe)],env=suite.ENV,check=True)
 baseline=build/'first_onset_golden'
 subprocess.run(flags+[str(suite.C/'catalog_probe.c'),*[str(x)for x in objects],'-o',str(baseline)],env=suite.ENV,check=True)
 baseline_result=subprocess.run([str(baseline)],env=suite.ENV,text=True,capture_output=True)
 (out/'first_onset_golden.jsonl').write_text(baseline_result.stdout)
 (out/'first_onset_golden.stderr').write_text(baseline_result.stderr)
 if baseline_result.returncode:raise RuntimeError(('baseline probe failed',baseline_result.stderr))
 baseline_rows=[json.loads(line)for line in baseline_result.stdout.splitlines()]
 if len(baseline_rows)!=66 or baseline_rows[-1]!=lock['golden']['catalog_summary']or suite.sha(suite.canonical(baseline_rows[:-1]))!=lock['golden']['catalog_rows_canonical_sha256']:raise ValueError('First-onset fixture disagrees with saved golden')
 rows=[]
 for mode in (0,1):
  name='legacy_repeated_step'if not mode else'callback_once_refresh'
  with (out/(name+'.jsonl')).open('w')as stdout,(out/(name+'.stderr')).open('w')as stderr:
   r=subprocess.run([str(exe),str(mode)],env=suite.ENV,stdout=stdout,stderr=stderr)
  if r.returncode:
   save(out/'FAILED.json',{'mode':name,'returncode':r.returncode,'stderr':(out/(name+'.stderr')).read_text()})
   raise RuntimeError(name+' failed; inspect FAILED.json')
  result=[json.loads(line)for line in (out/(name+'.jsonl')).read_text().splitlines()]
  if len(result)!=66 or result[-1]['status']!='PASS':raise ValueError('Incomplete catalog output')
  rows.append(result)
 # Only redundant equal-value apply call count may differ. Every score event,
 # ordered effective value transition, native onset and serialized callback/final
 # state digest must match. Hashes are finite noncryptographic diagnostics, not
 # a formal equivalence theorem or an audio comparison.
 mismatches=[]
 for old,new in zip(*rows):
  left={k:v for k,v in old.items()if k!='value_calls'};right={k:v for k,v in new.items()if k!='value_calls'}
  if left!=right:mismatches.append({'record':old.get('record'),'differences':{k:[left.get(k),right.get(k)]for k in left.keys()|right.keys()if left.get(k)!=right.get(k)}})
 if mismatches:
  save(out/'FAILED.json',{'status':'DIFFERENTIAL_MISMATCH','rows':mismatches})
  raise ValueError('Catalog callback differential mismatch')
 sys.path.insert(0,str(suite.ROOT/'srwf-code-recovery/tools'))
 from layer_score import decode
 expected=[]
 for i,row in enumerate(rows[1][:-1]):
  if row['record']!=i or row['generation']!=i+1 or not row['pause_resume']:raise ValueError('Coverage identity')
  folder=CACHE/f'record-{i}'
  profile=json.loads((folder/'stream-profile.json').read_text())
  counts={x:0 for x in('note','controller','program','bend')}
  for phase in ('first','steady'):
   p=folder/(phase+'.sfsc')
   if p.exists():
    _,wire=decode(p.read_bytes(),profile=profile)
    for e in wire:
     if e['type'] in counts:counts[e['type']]+=1
  if row['loops']<2 and not row['ended']:raise ValueError('Traversal unfinished')
  for actual,key in [('notes','note'),('controllers','controller'),('programs','program'),('bends','bend')]:
   if row[actual]<counts[key]or(row['ended']and row[actual]!=counts[key]):raise ValueError(('Incomplete event traversal',i,key,row[actual],counts[key]))
  expected.append({'record':i,'first_plus_one_steady_event_counts':counts,'coverage':'nonloop_score_and_gate_drain'if row['ended']else'full_first_plus_one_steady_and_callback_remainder'})
 if not(rows[1][14]['quality_flags']&8):raise ValueError('Extreme-LFO warning unexpectedly absent')
 verify_descriptors(desc,lock);suite.verify_sources();verify_candidate(CANDIDATE,CANDIDATE_SHA256)
 if any(sha(Path(p))!=d for p,d in source_hashes.items()):raise ValueError('Source changed during run')
 before=sum(x['value_calls']for x in rows[0][:-1]);after=sum(x['value_calls']for x in rows[1][:-1])
 report={'status':'PASS_ISOLATED_RUNTIME_LEGACY_ALL65_CALLBACK_DIFFERENTIAL_HOST','registrations':65,'cadence':{'numerator':44100,'denominator':5280,'output_samples_per_callback':735,'fraction_retained_across_songs':True},'summary':rows[1][-1],'mioconfirmed_source_record':31,'descriptor_proof':proof,'first_onset_saved_golden_match':True,'value_apply_calls':{'legacy':before,'callback':after,'reduction_ratio':1-after/before},'actual_rows':rows[1][:-1],'traversal_coverage':expected,'effect_vab_refusals':[10,18,23,32,35,40,41,45,46,49,52,53,54,62],'source_sha256':source_hashes,'seconds':round(time.monotonic()-started,3),'limits':['New canonical candidate identity; historical whole-cache equality remains failed (14 matched, 51 mismatched).','Host ASan/UBSan fixture, not hardware timing/audio or native SE coexistence.','Existing nominal native cadence: retained fraction 44100/(88*60) source steps per 735 samples, fixed now within a callback; physical jitter/cycle budget is not measured.','Round-robin 24-voice fake allocator with observed steals; no physical SPU/ADSR/sample-end simulation.','Original converter candidate limits, RR0 unmeasured timing contract, 14 DSP bus2/4 refusals and record14 extreme-LFO alias remain.','FNV64 field-serialization diagnostic hashes compare event order, effective values and callback/final state; not a formal collision-free proof.','Original Mio acceptance is not transferred to this shared driver; record31 is included only in these host regressions.','No GUI, media upload, raw RAM export, external source save or new IRQ.']}
 save(out/'verification.json',report)
 print(json.dumps({k:report[k]for k in('status','registrations','summary','value_apply_calls','seconds')},indent=2))
if __name__=='__main__':main()
