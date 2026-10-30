"""Own diagnostic addresses from exact linked symbols + pinned MIPS offsetof.
No RAM/MMIO is read or exported. Does not change the frozen resident or media.
"""
from pathlib import Path
import sys,json,subprocess,os,struct,hashlib
P=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic');ROOT=P.parents[4];OUT=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/native-switch-04/final/counter-map');B=Path('/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/native-switch-04/final/build-compact9');m=json.loads((B/'build.json').read_text());sy=m['symbols']
sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'));from build_mips import FLAGS,suite
lock=suite.verify_sources();z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';assert suite.sha(z.read_bytes())==lock['zig_binary_sha256']
rows=[]
def fields(symbol,typ,names,width=4,prefix=None):
 for n in names:rows.append(dict(name=(prefix or symbol)+'.'+n,symbol=symbol,expression=f'offsetof(struct {typ},{n})',width=width))
fields('status','lpr_diagnostics',['record','source_steps','ticks','at_sample'],prefix='lpr')
fields('status','lpr_diagnostics',['bound','fault','busy'],1,'lpr')
for n,width in [('session',4),('active_owner',4),('active_vab',4),('custom_active',4),('trial_fault',4)]:rows.append(dict(name=n,symbol=n,expression='0',width=width))
fields('rrd_diagnostics','rrd_status',['bound','record','generation','session','bank','service_calls','seq_closed','vab_deferred','vab_closed','fault','stop_requested','native_generation'],prefix='rrd')
fields('rrd_sidecar','rra_adapter',['consumed','releases','forces','errors','polls','dirty_mask'],prefix='rra')
fields('rrd_sidecar','rra_adapter',['pinned','failed','unknown_force'],1,'rra')
fields('rbg_diagnostics','rbg_status',['pending_mask','poison_mask','flush_serial','polls','free_calls','completed','faults'],prefix='rbg')
fields('rbg_diagnostics','rbg_status',['bound','producer_fault'],1,'rbg')
fields('rrd_domain','rqd_domain',['run_id','reason'],prefix='clock')
fields('rrd_domain','rqd_domain',['active','attempted'],1,'clock')
for n,w in [('selected.pinned',1),('layer.dropped',4),('layer.stolen',4),('layer.fault',1),('layer.unresolved',1)]:rows.append(dict(name='player.'+n,symbol='player',expression='offsetof(struct lp2_player,base)+offsetof(struct lp_player,'+n+')',width=w))
for i in range(16):rows.append(dict(name=f'rbg.generation[{i}]',symbol='rbg_diagnostics',expression=f'offsetof(struct rbg_status,generation)+4*{i}',width=4))
fields('player','lp2_player',['base.strict.failure','base.fault'],1,'player')
fields('player','lp2_player',['base.strict.failed_id','base.strict.failed_generation','base.clock.id','base.clock.last_tick'],prefix='player')
fields('native','snv_binding',['fault'],1,'native')
fields('native','snv_binding',['seq_context'],prefix='native')
fields('rmp_diagnostics','rmp_offsets',['frames','pending_calls','ready_calls','busy_skips','closed','unpinned','blocked'],prefix='mainpump')

for symbol,prefix in [('rmp_latest','probe.latest'),('rmp_last_blocked','probe.last_blocked')]:
 fields(symbol,'rmp_probe',['sequence','phase','frame','generation','reasons','dirty','tracked','force','state','bank_ready','generic_pending','native_busy','errors','rra_state','consumed','releases'],prefix=prefix)

source=OUT/'counter_offsets.c';source.write_text('#include <stddef.h>\n#include "common_runtime.h"\n#include "rr0_resident_glue.h"\n#include "rr0_main_probe.h"\nstruct rmp_offsets {uint32_t frames,pending_calls,ready_calls,busy_skips,closed,unpinned,blocked;};\nconst unsigned counter_offsets[]={'+','.join(r['expression']for r in rows)+'};\n')
obj=OUT/'counter_offsets.o';inc=sum([['-I',str(x)]for x in [P/'native-switch-04/final/src',P/'src',P/'run-domain',P/'generation-guard',ROOT/'srwf-recovery/private/native-entry-reconstruction/src',*suite.INCLUDES]],[])
subprocess.run([str(z),'cc',*FLAGS,*inc,'-c',str(source),'-o',str(obj)],env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(OUT/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(OUT/'cache-local')),check=True)
data=obj.read_bytes();shoff=struct.unpack_from('<I',data,32)[0];ents,n,ns=struct.unpack_from('<HHH',data,46);sh=[struct.unpack_from('<10I',data,shoff+i*ents)for i in range(n)];ss=sh[ns];names=data[ss[4]:ss[4]+ss[5]];ro=next(r for r in sh if names[r[0]:].split(b'\0')[0]==b'.rodata');values=struct.unpack_from('<'+'I'*len(rows),data,ro[4]);out=[]
for r,v in zip(rows,values):out.append(dict(name=r['name'],address=sy[r['symbol']]+v,address_hex=f'0x{sy[r["symbol"]]+v:08X}',width=r['width']))
result=dict(status='OWN_DIAGNOSTIC_ADDRESSES_NO_RUNTIME_READ',resident_template_sha256=m['resident_sha256'],fields=out,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),toolchain_sha256=lock['zig_binary_sha256'],native_bounded_optional={'vab_loaded_byte':'0x801512A8 + verified rrd.bank (0..15), read ONLY current own bank','vab_loaded_count':{'address_hex':'0x80151300','width':2}},limits=['Read-only bounded own diagnostics, no memory write/dump/savestate','Addresses apply ONLY to NEW diagnostic-probef3d8a288…9a58258 linked core (bound table copy retains addresses)','Clock/config attestation is not inferred from counters; verify host settings independently'])
result['native_bounded_optional'].update({'BGM_control_state':{'address_hex':'0x8014596B','width':1,'meaning':'native81playing,83fading,84paused'},'own_native_context_relative_fields':{'base':'readverified native.seq_context ONLYwhilecustom_active1','offsets':{'delta_left_s16':'0x48','delta_right_s16':'0x4A','volume_left_u16':'0x5C','volume_right_u16':'0x5E','flags_u32':'0x98','ramp_total_u32':'0x9C','ramp_elapsed_u32':'0xA0'},'limit':'Individual bounded own context fields only, noRAM/state dump'}})
(OUT/'counter-addresses.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps([r for r in out if r['name']in ['lpr.record','lpr.source_steps','lpr.bound','lpr.fault','trial_fault','rra.consumed','rra.releases','rra.forces','rra.errors','rra.unknown_force','rbg.pending_mask','rbg.completed','rbg.faults','clock.active','clock.reason']],indent=2))
