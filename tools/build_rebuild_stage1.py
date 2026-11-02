#!/usr/bin/env python3
"""Build an isolated F42 timing/selection rewrite, not a release or full redesign.

This stage deliberately retains old bank lifecycle to isolate timing changes.
The new switch backend must be connected before a stable release can be made.
"""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError('source shape changed: '+a[:90])
 return s.replace(a,b)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ('workspace','baseline','out'):ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--async-bank',action='store_true')
 ap.add_argument('--compile-prepared',action='store_true')
 ap.add_argument('--async-rr0',action='store_true')
 ap.add_argument('--fast-stop',action='store_true')
 ap.add_argument('--bounded-queue',action='store_true')
 ap.add_argument('--scope-bank',action='store_true')
 ap.add_argument('--retire-release',action='store_true')
 ap.add_argument('--fade-tails',action='store_true')
 ap.add_argument('--single-voice',action='store_true')
 ap.add_argument('--voice-index',action='store_true')
 ap.add_argument('--main-ticks',action='store_true')
 ap.add_argument('--f-v2-only',action='store_true',help='remove unused prototype player; retain native SEQ and all V2 lifetime checks')
 ap.add_argument('--asset-variant',type=Path,help='explicit private sample-density diagnostic manifest')
 ap.add_argument('--protect-pending-keyon',action='store_true')
 ap.add_argument('--protect-active-keyon',action='store_true')
 ap.add_argument('--checked-dsp2',type=Path,help='explicit hash-pinned private conditional DSP2 stage')
 a=ap.parse_args();root=a.workspace.resolve();base=a.baseline.resolve();out=a.out.resolve()
 if out.exists() or not out.is_relative_to(root):raise ValueError('fresh private output required')
 meta=json.loads((base/'build.json').read_text())
 if meta['resident_sha256'] not in ('6bf1c4176fb92e3836c316dc6425ed635f6a34cf4037325b0cb0ea512c050cab', 'e9555c27817b1e488bb49d026aecaf34bcde008d110dfcaaba373a6ec15d0509', 'b43237a44c228efa2cb70149ffaf68e438551407aabbfbc0cffd44e0f6f9cf9c', 'ccf1840d81ade9fdea8cf6ed167724e73e72f3a760a428ea6bf5be5cd382544f', '9cd130c9ed9257d9c594d7af6b642607292475024062ffda403bc1301d86bac9', '3a1b180f3be4c5b76dfb89f1ada8cd74e4985842c8813def51e3c3723ffe180c', '3692c24240d5726f52866c42002b4dff950f2e9ab45f04c787d560efd3c80b68'):raise ValueError('exact reviewed F42/menu50/menu52/menu53/menu54 baseline required')
 if sha(base/'FCORE.BIN') != meta['resident_sha256']:raise ValueError('baseline core identity mismatch')
 originals=[]
 for p,h in meta['source_sha256'].items():
  src=root/p
  if sha(src)!=h:raise ValueError(p)
  originals.append(src)
 out.mkdir(parents=True);srcdir=out/'src';srcdir.mkdir()
 repo=Path(__file__).resolve().parents[1]
 for name in ('source_batch.c','source_batch.h','fast_stop.c','fast_stop.h','queue_deadline.c','queue_deadline.h'):(srcdir/name).write_bytes((repo/'driver/rebuild'/name).read_bytes())
 def source(name):return next(p for p in originals if p.name==name).read_text()
 changed={}
 baseline_report=json.loads((base/'reconstruction-seven-report.json').read_text())
 if bool(a.checked_dsp2) != (baseline_report['profile'] in ('menu53-matrix','menu54-version-pair','menu55-startup','menu56-extra-cues')):
  raise ValueError('menu53 and checked DSP2 must be selected together')
 if a.checked_dsp2:
  from rebuild_checked_dsp2 import generate as checked_matrix
  changed['layer_profile_v2.c']=checked_matrix(source('layer_profile_v2.c'),root,base,a.checked_dsp2)
 variant=None
 if a.asset_variant:
  from rebuild_asset_variant import load as load_variant,streams as variant_streams
  variant,variant_files,variant_sha=load_variant(a.asset_variant,root)
  changed['streams.S']=variant_streams(source('streams.S'),variant_files,variant['baseline_sha256'])
 if a.single_voice:
  from rebuild_voice_single import generate as single_voice
  changed['native_voice_fade.c']=single_voice(source('native_voice_fade.c'))
  for name in ('voice_single.c','voice_single.h'):(srcdir/name).write_bytes((repo/'driver/rebuild'/name).read_bytes())
 if a.async_bank:
  from rebuild_async_bank import generate
  bank=next(p for p in originals if p.name=='rr0_bank_generations.c')
  changed['rr0_bank_generations.c']=generate(bank.read_bytes())
 if a.scope_bank:
  if not a.async_bank:raise ValueError('--scope-bank requires --async-bank')
  from rebuild_async_bank import scope_custom
  changed['rr0_bank_generations.c']=scope_custom(changed['rr0_bank_generations.c'])
  t='extern void rbg_mark_custom(unsigned);\n'+source('common_entry.c')
  t=replace(t,' rc=lpr_start(&selected,&native,64);', ' rbg_mark_custom((unsigned)vab);\n rc=lpr_start(&selected,&native,64);')
  changed['common_entry.c']=t
  t='extern void rbg_native_closed(unsigned);\n'+source('rr0_resident_glue.c')
  t=replace(t,'if(!rbg_close_or_defer(vab))f_native_vab_close(vab);', 'if(!rbg_close_or_defer(vab)){f_native_vab_close(vab);rbg_native_closed((unsigned)vab);}')
  t=replace(t,'if(*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)==0)rrd_diagnostics.vab_closed=1;', 'if(*(volatile uint8_t*)(0x801512a8u+rrd_diagnostics.bank)==0){rrd_diagnostics.vab_closed=1;rbg_native_closed(rrd_diagnostics.bank);}')
  changed['rr0_resident_glue.c']=t
 if a.retire_release:
  if not (a.scope_bank and a.fast_stop):raise ValueError('--retire-release requires scoped bank and fast stop')
  from rebuild_async_bank import retire_silent_release
  changed['rr0_bank_generations.c']=retire_silent_release(changed['rr0_bank_generations.c'])
  changed['common_entry.c']='#include "fast_stop.h"\n'+changed['common_entry.c']+'''
/* Called with native exclusion held, after the bank observer has proved a
 * consumed OFF in this epoch and >=8 elapsed samples. It never frees memory. */
void srwf_retiring_release(unsigned b,unsigned v){
 srf_retire_silent_locked(&epochs,&shadow,masks,b,v);
}
'''
 if a.async_rr0:
  from rebuild_async_rr0 import generate
  rr=next(p for p in originals if p.name=='rr0_native_adapter.c')
  header=root/'srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/src/rr0_native_adapter.h'
  changed['rr0_native_adapter.c'],h=generate(rr.read_bytes(),header.read_bytes())
  (srcdir/'rr0_native_adapter.h').write_text(h)
 if a.fade_tails:
  if not a.fast_stop:raise ValueError('--fade-tails requires --fast-stop receipts')
  from rebuild_fade import generate
  changed['common_entry.c']=generate(changed.get('common_entry.c',source('common_entry.c')))
 if a.fast_stop:
  t=source('srwf_layer_native.c')
  t='#include \"fast_stop.h\"\n'+t
  t=replace(t,'if(!rc){a->tails[j].event=', 'if(!rc){srf_remember(&a->tails[j].token);a->tails[j].event=')
  changed['srwf_layer_native.c']=t
  t='#include \"fast_stop.h\"\n'+source('common_runtime.c')
  t=replace(t,' if(rrd_is_layer(&player.base.layer)){\n  (void)lsp_stop', ' (void)srf_fast_stop(&player.base.layer);\n if(rrd_is_layer(&player.base.layer)){\n  (void)lsp_stop')
  changed['common_runtime.c']=t
 if a.bounded_queue:
  t=source('rr0_main_pump.c')
  t='#include \"queue_deadline.h\"\nstruct srq_gate srwf_queue_gate;\n'+t
  t=replace(t,' return blocked;',' return srq_wait(&srwf_queue_gate,blocked,rmp_diagnostics.frames,120u);')
  changed['rr0_main_pump.c']=t
 s=source('resident_bank.c')
 s=replace(s,'struct sr_resident_ticket {','struct sr_resident_ticket {\n struct slc_player clocks[SR_RESIDENT_MAX_SONGS];\n struct slp_state states[SR_RESIDENT_MAX_SONGS];')
 s=replace(s,'for(i=0;i<b->count;i++)if(validate_one(w,&storage,entries+i))goto done;',
 'for(i=0;i<b->count;i++){if(validate_one(w,&storage,entries+i))goto done;storage.clocks[i]=w->next;storage.states[i]=w->profile;}')
 s=replace(s,'if(a!=t->links[i].assets||validate_one(w,t,t->links+i))return SR_INVALID;',
 'if(a!=t->links[i].assets)return SR_INVALID;w->next=t->clocks[i];w->profile=t->states[i];w->first=w->next.first;w->steady=w->next.steady;')
 if a.compile_prepared:
  s=replace(s,'struct sr_resident_ticket {','extern const struct slc_player sr_boot_clocks[];\nextern const uint32_t sr_boot_clock_count;\nstruct sr_resident_ticket {')
  s=replace(s,'for(i=0;i<b->count;i++){if(validate_one(w,&storage,entries+i))goto done;storage.clocks[i]=w->next;storage.states[i]=w->profile;}',
   'if(sr_boot_clock_count!=b->count)goto done;for(i=0;i<b->count;i++){unsigned ch;if(sr_boot_clocks[i].first.data!=entries[i].song->score)goto done;storage.clocks[i]=sr_boot_clocks[i];storage.states[i].profile=entries[i].song->profile;storage.states[i].master_left=storage.states[i].master_right=127;for(ch=0;ch<16;ch++){storage.states[i].channels[ch].volume=storage.states[i].channels[ch].expression=storage.states[i].channels[ch].combined=127;storage.states[i].channels[ch].pan=255;}}')
  start=s.index('static int no_on(');end=s.index('static int identity(',start);s=s[:start]+s[end:]
 changed['resident_bank.c']=s
 s=source('lfo_player.c')
 old='int slp2_native_bind(struct slp2_native*b,struct sln_adapter*a,struct snv_binding*n,'
 s=replace(s,old,'static int bind_impl(unsigned prepared,struct slp2_native*b,struct sln_adapter*a,struct snv_binding*n,')
 s=replace(s,'||slp2_init(&validate,s->profile))','||(!prepared&&slp2_init(&validate,s->profile)))')
 params='struct slp2_native*b,struct sln_adapter*a,struct snv_binding*n,const struct sln_region*r,uint32_t count,struct slp_state*s,const struct slm_region*m,const struct srp_tables*t,struct slr_pool*p,uint32_t g,uint32_t now'
 s+='\nint slp2_native_bind('+params+'){return bind_impl(0,b,a,n,r,count,s,m,t,p,g,now);}\n'
 s+='int slp2_native_bind_prepared('+params+'){return bind_impl(1,b,a,n,r,count,s,m,t,p,g,now);}\n'
 changed['lfo_player.c']=s
 s=source('common_player_v2.c')
 s=s.replace('slp2_native_bind(', 'slp2_native_bind_prepared(')
 start=s.index(' slc_init(&x->next);x->next.generation=')
 end=s.index(' if(sr_pin(',start)
 s=s[:start]+''' /* Selected boot template is already validated and immutable. */
 x->next.generation=q->selected.generation+1;x->next.id=n->last_note;
 x->next.io=io;g=x->next.generation;
'''+s[end:]
 start=s.index(' for(i=0;i<steps;i++){',s.index('int lp2_callback('));end=s.index(' p->busy=0;return r;',start)
 s=s[:start]+''' r=refresh(p,g,now);
 if(!r)r=srb_advance(&p->base.clock,g,steps,budget,0,0);
 if(p->base.strict.failure&&!r)r=LP_FAILED;
 if(r){(void)lsp_stop(&p->base.strict,&p->base.clock,g);p->base.fault=1;}
'''+s[end:]
 s=s.replace(' unsigned i;int r;\n /* Reject invalid batch', ' int r;\n /* Reject invalid batch')
 s=s.replace('#include "resident_bank_internal.h"','#include "resident_bank_internal.h"\n#include "source_batch.h"\nextern int slp2_native_bind_prepared('+params+');')
 if a.fast_stop:
  s='#include \"fast_stop.h\"\n'+s
  s=replace(s,' r=lp_stop(&p->base,g);',' (void)srf_fast_stop(&p->base.layer);r=lp_stop(&p->base,g);')
 changed['common_player_v2.c']=s
 if a.voice_index:
  from rebuild_voice_index import generate as voice_index
  header=root/'srwf-recovery/private/native-entry-reconstruction/src/srwf_layer_native.h'
  changed['srwf_layer_native.c'],h=voice_index(changed.get('srwf_layer_native.c',source('srwf_layer_native.c')),header.read_text())
  (srcdir/'srwf_layer_native.h').write_text(h)
 if a.main_ticks:
  if not a.bounded_queue:raise ValueError('--main-ticks requires --bounded-queue')
  from rebuild_main_ticks import generate as main_ticks
  changed['common_entry.c'],changed['rr0_main_pump.c']=main_ticks(changed.get('common_entry.c',source('common_entry.c')),changed.get('rr0_main_pump.c',source('rr0_main_pump.c')))
  for name in ('main_ticks.c','main_ticks.h'):(srcdir/name).write_bytes((repo/'driver/rebuild'/name).read_bytes())
 if a.protect_pending_keyon:
  from rebuild_pending_keyon import generate as pending_keyon
  changed['common_entry.c']=pending_keyon(changed.get('common_entry.c',source('common_entry.c')),active=a.protect_active_keyon)
  for name in ('pending_keyon.c','pending_keyon.h'):(srcdir/name).write_bytes((repo/'driver/rebuild'/name).read_bytes())
 elif a.protect_active_keyon:raise ValueError('--protect-active-keyon requires --protect-pending-keyon')
 if a.f_v2_only:
  if not a.compile_prepared:raise ValueError('--f-v2-only requires prepared V2 clocks')
  from rebuild_f_v2_only import generate as f_v2_only
  changed.update(f_v2_only(lambda name:changed[name] if name in changed else source(name)))
 for name,s in changed.items():(srcdir/name).write_text(s)
 sources=[srcdir/p.name if p.name in changed else p for p in originals]+[srcdir/'source_batch.c']
 if a.fast_stop:sources.append(srcdir/'fast_stop.c')
 if a.bounded_queue:sources.append(srcdir/'queue_deadline.c')
 if a.single_voice:sources.append(srcdir/'voice_single.c')
 if a.main_ticks:sources.append(srcdir/'main_ticks.c')
 if a.protect_pending_keyon:sources.append(srcdir/'pending_keyon.c')
 private=root/'srwf-recovery/private';family=private/'family-pack-work/rr0/resident-diagnostic'
 sys.path.insert(0,str(private/'reconstruction-v5'));from build_mips import FLAGS,suite
 includes=[srcdir,family/'native-switch-04/final/src',family/'stop-failure-02/quiet-fix/src',family/'stop-failure-02/quiet-fix/generation-guard',family/'src',family/'run-domain',family/'generation-guard',family/'converter/generated',private/'native-entry-reconstruction/src',*suite.INCLUDES]
 if a.compile_prepared:
  host_sources=[repo/'driver/rebuild/emit_prepared_clocks.c',*[root/'srwf-code-recovery/driver'/('srwf_'+n+'.c') for n in ('layer_clock','layer_stream','source_tempo')],base/'assets.c',base/'streams.S',*sorted(base.glob('profile-*.c'))]
  if variant:host_sources=[srcdir/'streams.S' if p==base/'streams.S' else p for p in host_sources]
  host_sources += [private/'astra-common-converter'/p for p in ('runtime_profile/layer_profile_v2.c','runtime_lfo_bridge/source_metadata.c','runtime_lfo/source_pitch.c','lfo/scsp_lfo.c')]
  subprocess.run(['cc','-std=c11','-O2',*sum((['-I',str(x)] for x in suite.INCLUDES),[]),*map(str,host_sources),'-o',str(out/'emit-prepared')],check=True)
  with (srcdir/'prepared.c').open('w') as stream:subprocess.run([str(out/'emit-prepared')],stdout=stream,check=True)
  sources.append(srcdir/'prepared.c')
 zig=root/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
 env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(out/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(out/'cache-local'))
 objs=[]
 for i,p in enumerate(sources):
  obj=out/f'{i}-{p.stem}.o';objs.append(obj)
  subprocess.run([str(zig),'cc',*FLAGS,*(['-include',str(srcdir/'srwf_layer_native.h')] if a.voice_index and p.suffix=='.c' else []),*(['-include',str(srcdir/'rr0_native_adapter.h')] if a.async_rr0 and p.suffix=='.c' else []),'-DSRWF_RR0_DIAGNOSTIC=1','-DSRWF_RR0_RUN_ID=1',*sum((['-I',str(x)] for x in includes),[]),'-c',str(p),'-o',str(obj)],env=env,check=True)
 ld=out/'resident.ld';ld.write_bytes((base/'resident.ld').read_bytes())
 elf=out/'resident.elf'
 subprocess.run([str(zig),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,'+str(ld),*map(str,objs),'-o',str(elf)],env=env,check=True)
 if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('unresolved symbols')
 symbols={x[2]:int(x[0],16) for row in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines() if len(x:=row.split())==3}
 # Use the established ELF section reader, with the 4 MiB resident bound.
 import struct
 data=elf.read_bytes();off=struct.unpack_from('<I',data,32)[0];ent,n,_=struct.unpack_from('<HHH',data,46)
 rows=[struct.unpack_from('<10I',data,off+i*ent) for i in range(n)];alloc=[r for r in rows if r[2]&2 and r[5]]
 end=max(r[3]+r[5] for r in alloc)
 if min(r[3] for r in alloc)!=0x80200000 or end>0x80600000:raise ValueError('resident bounds')
 image=bytearray((end-0x80200000+2047)&~2047)
 for r in alloc:
  if r[1]==1:image[r[3]-0x80200000:r[3]-0x80200000+r[5]]=data[r[4]:r[4]+r[5]]
  elif r[1]!=8:raise ValueError('ELF section type')
 (out/'FCORE.BIN').write_bytes(image)
 report=dict(status='LINKED_STAGE1_NOT_GAME_TESTED_NOT_FULL_REDESIGN',baseline_core_sha256=meta['resident_sha256'],core_sha256=sha(out/'FCORE.BIN'),resident_bytes=len(image),symbols=symbols,
 source_sha256={str(p.relative_to(root)):sha(p) for p in sources},
 limits=['Old polling and bank lifecycle deliberately retained in stage1 comparison.', 'Prepared cache relies on immutable resident payload after boot.', 'Native callback ownership equivalence and real guest time not yet verified.'])
 (out/'stage1-build.json').write_text(json.dumps(report,indent=2)+'\n')
 # Authenticated loader/assembler metadata for this separate diagnostic build.
 stage='stage10-transition-fade' if a.fade_tails else 'stage8-silent-retirement' if a.retire_release else 'stage7-scoped-lifecycle' if a.scope_bank else 'stage6-bounded-queue' if a.bounded_queue else 'stage5-explicit-fast-stop' if a.fast_stop else 'stage4-async-rr0' if a.async_rr0 else 'stage3-build-time-validation' if a.compile_prepared else ('stage2-async-bank' if a.async_bank else 'stage1-clock')
 if a.single_voice:stage+='-single-voice'
 if a.voice_index:stage+='-voice-index'
 if a.main_ticks:stage+='-main-ticks'
 if a.protect_pending_keyon:stage+='-pending-keyon'
 if a.protect_active_keyon:stage+='-active-keyon'
 if a.checked_dsp2:stage+='-checked-dsp2'
 if a.f_v2_only:stage+='-f-v2-only'
 report['stage']=stage
 report['generated_header_sha256']={p.name:sha(p) for p in sorted(srcdir.glob('*.h'))}
 report['generator_sha256']={str(p.relative_to(repo)):sha(p) for p in [Path(__file__).resolve(),repo/'driver/rebuild/emit_prepared_clocks.c',repo/'tools/rebuild_async_bank.py',repo/'tools/rebuild_async_rr0.py',repo/'tools/rebuild_fade.py']}
 if a.single_voice:report['generator_sha256']['tools/rebuild_voice_single.py']=sha(repo/'tools/rebuild_voice_single.py')
 if a.voice_index:report['generator_sha256']['tools/rebuild_voice_index.py']=sha(repo/'tools/rebuild_voice_index.py')
 if a.main_ticks:report['generator_sha256']['tools/rebuild_main_ticks.py']=sha(repo/'tools/rebuild_main_ticks.py')
 if a.protect_pending_keyon:report['generator_sha256']['tools/rebuild_pending_keyon.py']=sha(repo/'tools/rebuild_pending_keyon.py')
 if variant:report['generator_sha256']['tools/rebuild_asset_variant.py']=sha(repo/'tools/rebuild_asset_variant.py')
 if a.checked_dsp2:report['generator_sha256']['tools/rebuild_checked_dsp2.py']=sha(repo/'tools/rebuild_checked_dsp2.py')
 if a.f_v2_only:
  report['generator_sha256']['tools/rebuild_f_v2_only.py']=sha(repo/'tools/rebuild_f_v2_only.py')
  removed=('lp_start','lp_start_resident','lp_step','legacy_start','legacy_step','legacy_stop')
  if any(name in symbols for name in removed):raise ValueError('prototype player survived F-only link')
  report['f_v2_only']=dict(removed_symbols=list(removed),native_seq_retained=True,integrity_checks_retained=True)
 if a.bounded_queue:report['limits'][0]='Retained bank blocks BGM queue for at most 120 MAIN frames, then native failure path may consume request; no unsafe free or automatic retry.'
 elif a.async_rr0:report['limits'][0]='Generic and record9 observers are asynchronous; old MAIN queue gate remains pending migration.'
 elif a.async_bank:report['limits'][0]='Generic bank observer is asynchronous; record9 adapter and old MAIN gate remain pending migration.'
 (out/'stage1-build.json').write_text(json.dumps(report,indent=2)+'\n')
 meta['symbols']=symbols;meta['resident_sha256']=sha(out/'FCORE.BIN');meta['resident_bytes']=len(image)
 meta['elf_sha256']=sha(elf);meta['source_sha256']=report['source_sha256']
 meta['code_ranges']=[[r[3],r[3]+r[5]] for r in alloc if r[2]&4]
 meta['zero_ranges']=[[symbols['__bss_start'],symbols['__bss_end']]]
 for row in meta['new_scalar_hooks']:
  if row['replacement']:
   row['replacement']=(row['replacement']&0xfc000000)|((symbols[row['symbol']]>>2)&0x3ffffff)
 (out/'build.json').write_text(json.dumps(meta,indent=2)+'\n')
 planner=family/'main-pump-03/queue-gate/plan_hooks_gate.py'
 text=planner.read_text().replace('/workspace/scratch/879b949cdddc',str(root))
 old_argv=sys.argv
 try:
  sys.argv=[str(planner),'--build',str(out)]
  exec(compile(text,str(planner),'exec'),{'__file__':str(planner),'__name__':'__main__'})
 finally:sys.argv=old_argv
 import importlib.util
 extension=private/'soundselect-extension/prepare_extension.py'
 spec=importlib.util.spec_from_file_location('rebuild_soundselect',extension);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 target=(private/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes()
 extra=module.patch_plan(target,symbols['srwf_soundselect_table'],symbols['srwf_soundselect_label'])
 plan=json.loads((out/'hook-plan.json').read_text())
 plan['scalar_patches'] += [dict(address=x,preimage=y,replacement=z,symbol='soundselect') for x,y,z in extra]
 plan['scalar_count']=42;plan['future_total_scalar_count']=43
 plan['limits']=report['limits'];(out/'hook-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 inherited=json.loads((base/'reconstruction-seven-report.json').read_text());inherited['core_sha256']=sha(out/'FCORE.BIN')
 if variant:inherited['asset_variant']={'path':str(a.asset_variant.resolve().relative_to(root)),'sha256':variant_sha}
 if a.checked_dsp2:
  from rebuild_checked_dsp2 import HASHES
  inherited['checked_dsp2']={'path':str(a.checked_dsp2.resolve().relative_to(root)),'sha256':HASHES}
 inherited['redesign_stage']=stage;inherited['limits']=report['limits']
 (out/'reconstruction-seven-report.json').write_text(json.dumps(inherited,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k not in ('symbols','source_sha256')},indent=2))
if __name__=='__main__':main()
