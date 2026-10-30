"""Full host common-player repeated-step/callback differential for linked v1.

Uses exact private linked-v1 descriptor/streams/profile, unchanged current
common source and fake round-robin observed native allocator. Exercises first
and >=one steady traversal, pause/resume, off/stop, lease steals. No SPU,
physical timing, actual native KeyOn/Flush, emulator or audio proof.
"""
from pathlib import Path
import json, os, subprocess, sys, tempfile, hashlib
import route_plan as r
P=Path(__file__).resolve().parent;BUILD=P/'linked-diagnostic-v1'
sys.path.insert(0,str(r.TOOLS/'common-current'));import suite
N=r.ROOT/'srwf-recovery/private/native-entry-reconstruction';Q=r.ROOT/'srwf-recovery/private/reconstruction-v5/catalog-tests'

def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('source anchor '+a[:60])
 return s.replace(a,b,1)

def main():
 if not __debug__:raise RuntimeError('assertions required')
 meta=json.loads((BUILD/'build.json').read_text())
 if meta['resident_sha256']!='2df7bb3bd2a5e8dd50716cae2bd1a7ea6b06d35c96950f7d1e7533cb6b18f619':raise ValueError('linked identity')
 source=(Q/'catalog_diff.c').read_text()
 source=source.replace('#include "common_player_v2.h"','#include "common_player_v2.h"\nvoid srwf_native_alloc_observe_impl(unsigned);\nvoid srwf_native_alloc_observe(unsigned v){srwf_native_alloc_observe_impl(v);}')
 source=replace(source,'static uint32_t now,callback_index,cadence_fraction;', 'static uint32_t fixed_ids[3],fixed_counts[3];static uint32_t now,callback_index,cadence_fraction;')
 source=replace(source,'assert(v<24);value_calls++;','assert(v<24);for(unsigned j=0;j<3;j++)if(fixed_ids[j]&&fixed_ids[j]==note)assert(x.pitch==2048);value_calls++;')
 old='int __wrap_sln_on(void*c,uint32_t g,uint32_t id,const struct sfl_event*e){assert(e->kind<6);events[e->kind]++;trace_header(1,g,id);event(&event_hash,e);return __real_sln_on(c,g,id,e);}'
 new='int __wrap_sln_on(void*c,uint32_t g,uint32_t id,const struct sfl_event*e){assert(e->kind<6);if(e->region>=17&&e->region<20){unsigned k=e->region-17;assert(e->channel==12&&e->key==78&&e->program==11&&e->sample==e->region&&e->pitch==2048);fixed_ids[k]=id;fixed_counts[k]++;}events[e->kind]++;trace_header(1,g,id);event(&event_hash,e);return __real_sln_on(c,g,id,e);}'
 source=replace(source,old,new)
 source=replace(source,'unsigned v=calls++%24;unsigned char*r=records+v*54;(void)c;assert(velocity==127&&pan==64);','unsigned v=calls++%24;unsigned char*r=records+v*54;(void)c;assert(velocity==127&&pan==64);if(program>=17&&program<=19)assert(key==78);')
 source=replace(source,'assert(technical_bank.count==65);','assert(technical_bank.count==5);')
 source=replace(source,'for(r=0;r<65;r++){','for(r=3;r<4;r++){')
 source=replace(source,'assert(g==r+1&&!sln_tail_mode','assert(g==1&&!sln_tail_mode')
 source=replace(source,'assert(calls>first_calls&&paused);','assert(calls>first_calls&&paused);assert(fixed_counts[0]>=2&&fixed_counts[1]>=2&&fixed_counts[2]>=2);')
 source=replace(source,'"registrations\\":65', '"registrations\\":1') if '"registrations\\":65' in source else source
 flags=suite.FLAGS[:1]+['-I',str(N/'src')]+suite.FLAGS[1:]+['-fno-pie','-no-pie']
 sources=[]
 for src in suite.SOURCES:
  if src.name in ('common_player_v2.c','srwf_layer_native.c'):src=N/'src'/src.name
  elif src.name=='srwf_native_voice.c':src=N/'src/native_voice_fade.c'
  sources.append(src)
 sources += [BUILD/'assets.c',BUILD/'streams.S']
 for record in (7,8,9,14,61):sources.append(BUILD/'profile-14.c' if record==14 else r.ROOT/'srwf-recovery/private/family-pack-work/build-01'/f'profile-{record}.c')
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);(t/'harness.c').write_text(source);exe=t/'loop'
  wraps=['sov_apply_locked','srt_apply_locked','sln_on','sln_off','sln_control','sln_cancel']
  cmd=flags+[str(t/'harness.c'),*[str(x)for x in sources],*[f'-Wl,--wrap={x}' for x in wraps],'-o',str(exe)]
  env=dict(suite.ENV,ASAN_OPTIONS='detect_leaks=0');run=subprocess.run(cmd,env=env,capture_output=True,text=True)
  if run.returncode:raise RuntimeError('host compile: '+run.stderr[-5000:])
  rows=[]
  for mode in (0,1):
   x=subprocess.run([str(exe),str(mode)],env=env,text=True,capture_output=True)
   if x.returncode:raise RuntimeError('mode%d: %s'%(mode,x.stderr[-5000:]))
   data=[json.loads(line) for line in x.stdout.splitlines()];rows.append(data[0])
  a,b=({k:v for k,v in z.items() if k!='value_calls'} for z in rows)
  if a!=b:raise ValueError('legacy/callback differential mismatch')
  if rows[1]['record']!=3 or rows[1]['loops']<2 or not rows[1]['pause_resume'] or not rows[1]['quality_flags']&8:raise ValueError('incomplete traversal/quality warning')
  result={'status':'PASS_HOST_FIRST_PLUS_STEADY_CALLBACK_DIFFERENTIAL','resident_sha256':meta['resident_sha256'],
    'fixture':'native keyon/allocator/physical ADSR and SPU replaced with 24-voice round-robin fake; actual C player/control/leases',
    'coverage':'first + at least one steady traversal; pause/resume and logical stop; three mapped phrase onsets each >=2; every retained mapped live/tail update pitch2048',
    'rows':rows,'harness_sha256':hashlib.sha256(source.encode()).hexdigest(),'limits':['Host ASan/UBSan, not original MIPS dispatcher or actual audio.',
      'No SPU sample end, reverb/SE/allocator overlap, physical voice retirement or scheduler-clock qualification.',
      'Pitch stream is nominal selected-phase approximation; high-LFO warning intentionally remains.']}
  path=BUILD/'host-loop-test.json';path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
