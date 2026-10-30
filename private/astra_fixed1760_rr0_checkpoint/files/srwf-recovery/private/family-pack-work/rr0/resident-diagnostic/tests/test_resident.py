"""Changed linked RR0 resident + authenticated native instructions, synthetic RAM/SPU.
No original bytes, live state, media, ROM, waveform or disassembly is exported.
Instruction-derived synthetic ticks are NOT DuckStation cycle/WCET evidence.
"""
from pathlib import Path
import argparse,copy,hashlib,json,os,struct,subprocess,sys,time
P=Path(__file__).resolve().parent;D=P.parent;ROOT=D
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
N=ROOT/'srwf-recovery/private/native-entry-reconstruction'
sys.path.insert(0,str(N));from test_linked import VM,Counter,signed
from test_lifecycle import fixture as original_fixture
CTX=0x80610000;H=0x80611000;PROG=0x80612000;TONE=0x80613000;TAB=0x80614000
REC=0x80150a90;KON=0x80150a80;KOF=0x80151188
class SPU:
 def __init__(self):self.now=0;self.generated=0;self.pending_on=0;self.pending_off=0;self.endx=0xffffff;self.spucnt=0x8000;self.delay=[0]*24;self.release=[0]*24;self.env=[0]*24;self.reg={};self.onsets=[];self.offs=[];self.io=[];self.env_override={}
 def sync(self):
  for sample in range(self.generated+1,self.now//768+1):
   for v in range(24):
    if self.delay[v]:
     if self.delay[v]==4:self.endx&=~(1<<v)
     self.delay[v]-=1
    if self.release[v]:
     self.release[v]-=1
     if not self.release[v]:self.env[v]=0
   if sample%2==0:
    on,off=self.pending_on,self.pending_off;self.pending_on=self.pending_off=0
    for v in range(24):
     if off>>v&1:self.offs.append((sample,v));self.release[v]=6
     if on>>v&1:self.onsets.append((sample,v));self.delay[v]=4;self.release[v]=0;self.env[v]=0x4000
  self.generated=self.now//768
 def read(self,a):
  if a in(0x1f801d9c,0x1f801d9e):self.sync();return(self.endx>>(16 if a&2 else 0))&65535
  if a in(0x1f801d88,0x1f801d8a):return(self.pending_on>>(16 if a&2 else 0))&65535
  if a in(0x1f801d8c,0x1f801d8e):return(self.pending_off>>(16 if a&2 else 0))&65535
  if a==0x1f801daa:return self.spucnt
  if a==0x1f801dae:return self.spucnt&0x3f
  if 0x1f801c00<=a<0x1f801d80 and a&15==12:self.sync();v=(a-0x1f801c0c)//16;return self.env_override.get(v,self.env[v])
  return self.reg.get(a,0)
 def write(self,a,value,pc):
  self.io.append((a,value,pc));self.sync();self.reg[a]=value
  if a in(0x1f801d88,0x1f801d8a):shift=16 if a&2 else 0;self.pending_on=(self.pending_on&~(65535<<shift))|(value<<shift)
  if a in(0x1f801d8c,0x1f801d8e):shift=16 if a&2 else 0;self.pending_off=(self.pending_off&~(65535<<shift))|(value<<shift)
  if a==0x1f801daa:self.spucnt=value
class RRVM(VM):
 def __init__(self,build):super().__init__(build);self.spu=SPU();self.ticks=0;self.timer_stationary=None;self.timer_reads=0;self.native_counts={};self.offsets={};self._lpr_address=0;self._rbg_address=0;self.peripheral={};self.dma_event=False;self.bios_events=[]
 def get(self,a,size=4):
  p=a&0x1fffffff
  if 0x1f801000<=p<0x1f801100:return self.peripheral.get(p,0)
  if 0x1f801c00<=p<0x1f801e00:
   assert size==2,(hex(a),size);self.spu.now=self.ticks;return self.spu.read(p)
  if 0x1f801100<=p<0x1f801130:
   assert p==0x1f801120 and size==2,('unexpected timer access',hex(p),size);self.timer_reads+=1;return(self.ticks if self.timer_stationary is None else self.timer_stationary)&65535
  return super().get(a,size)
 def put(self,a,v,size=4):
  p=a&0x1fffffff
  if 0x1f801000<=p<0x1f801100:
   self.peripheral[p]=v&((1<<(8*size))-1)
   if p==0x1f8010c8 and v&0x1000000:self.peripheral[p]&=~0x1000000;self.dma_event=True
   return
  if 0x1f801c00<=p<0x1f801e00:
   assert size==2;self.spu.now=self.ticks;self.spu.write(p,v&65535,self.pc);return
  return super().put(a,v,size)
 def step(self):
  if self.pc==0xb0:
   fn=self.r[9];assert fn in(0x0a,0x0b),('unexpected BIOS event',fn)
   result=int(self.dma_event);self.bios_events.append((fn,result));self.dma_event=False;self.stub_return(result);self.ticks+=1;return
  self.ticks+=1
  if self.pc in(0x800fea48,0x800ff0f0,0x800fb898,0x800f72b4,0x80101738,0x800fdcc8,0x80101b38,0x801022f8,0x80102578):self.native_counts[self.pc]=self.native_counts.get(self.pc,0)+1
  return super().step()
 def clone(self):
  q=copy.copy(self);q.ram=bytearray(self.ram);q.r=self.r[:];q.code=dict(self.code);q.spu=copy.deepcopy(self.spu);q.executed=Counter();q.writes=Counter();q.calls=[];q.hooks={};q.load_hazards=[];q.native_counts=dict(self.native_counts);q.peripheral=dict(self.peripheral);q.bios_events=list(self.bios_events);return q
 def addr(self,n):return self.sy[n]
 def field(self,n,field,size=4):return self.get(self.sy[n]+self.offsets[field],size)
 def adapter(self,field,size=4):return self.field('rrd_sidecar','a.'+field,size)
 def slot(self,v,field,size=4):return self.get(self.sy['rrd_sidecar']+self.offsets['a.slots']+v*self.offsets['slot.size']+self.offsets[field],size)
 def diag(self):return {n:self.get(self.sy['rrd_diagnostics']+4*i)for i,n in enumerate(['bound','record','generation','session','bank','bank_address','bank_header','service_calls','seq_closed','vab_deferred','vab_closed','fault','stop_requested','native_generation'])}
 def rbg(self):
  if not self._rbg_address:self.call('rbg_status',align=0);self._rbg_address=self.r[2]
  a=self._rbg_address
  result={n:self.get(a+4*i)for i,n in enumerate(['pending_mask','poison_mask','flush_serial','polls','free_calls','completed','faults'])}
  result['generation']=[self.get(a+28+4*i)for i in range(16)];result['historical_mask']=[self.get(a+92+4*i)for i in range(16)];return result
 def lpr(self):
  if not self._lpr_address:
   self.call('lpr_status',align=0);self._lpr_address=self.r[2]
  a=self._lpr_address;return dict(zip(['ticks','source_steps','at_sample','source_fraction','budget','record','quality','initialized','bound','busy','fault'],[self.get(a+4*i)for i in range(7)]+[self.get(a+28+i,1)for i in range(4)]))
 def tick(self,align=4):self.call(0x800fa978,align=align,limit=10000000)
 def advance(self,n):self.ticks+=n;self.spu.now=self.ticks;self.spu.sync()

def offsets(build):
 # Compile constants under the SAME pinned MIPS ABI instead of guessing host sizes.
 sys.path.insert(0,str(ROOT/'srwf-recovery/private/reconstruction-v5'));from build_mips import FLAGS,suite
 fields={'slot.size':'sizeof(struct rra_slot)','a.slots':'offsetof(struct rra_adapter,slots)',**{'a.'+n:'offsetof(struct rra_adapter,'+n+')'for n in ['layer','dirty_mask','bank_generation','consumed','releases','forces','errors','pinned','failed','unknown_force']},'s.tracked':'offsetof(struct rra_slot,tracked)','s.force_pending':'offsetof(struct rra_slot,force_pending)','s.koff_consumed':'offsetof(struct rra_slot,koff_consumed)','s.phase':'offsetof(struct rra_slot,gate)+offsetof(struct rrn_gate,phase)','s.gate_requested':'offsetof(struct rra_slot,gate)+offsetof(struct rrn_gate,gate_requested)','s.note':'offsetof(struct rra_slot,gate)+offsetof(struct rrn_gate,identity)+offsetof(struct rrn_identity,note)','epoch.size':'sizeof(struct svl_context)','n.epochs':'offsetof(struct snv_binding,epochs)','n.session':'offsetof(struct snv_binding,session)','n.last_note':'offsetof(struct snv_binding,last_note)','n.valid':'offsetof(struct snv_binding,valid)','n.notes':'offsetof(struct snv_binding,notes)','token.size':'sizeof(struct svl_token)','layer.notes':'offsetof(struct sln_adapter,notes)','note.size':'sizeof(struct sln_note)','note.live':'offsetof(struct sln_note,live)','selected.pinned':'offsetof(struct lp2_player,base)+offsetof(struct lp_player,selected)+offsetof(struct sr_selection,pinned)',**{'io.'+n:'offsetof(struct lp2_player,base)+offsetof(struct lp_player,clock)+offsetof(struct slc_player,io)+offsetof(struct slc_io,'+n+')'for n in ['context','on','off','cancel']}}
 src=P/'offsets.c';src.write_text('#include <stddef.h>\n#include "common_player_v2.h"\n#include "rr0_resident_glue.h"\nconst unsigned offsets[]={'+','.join(fields.values())+'};\n')
 out=P/'offsets.o';z=ROOT/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig';inc=sum([['-I',str(x)]for x in [D/'src',D/'run-domain',D/'generation-guard',N/'src',*suite.INCLUDES]],[])
 subprocess.run([str(z),'cc',*FLAGS,*inc,'-c',str(src),'-o',str(out)],env=dict(suite.ENV,ZIG_GLOBAL_CACHE_DIR=str(P/'cache-global'),ZIG_LOCAL_CACHE_DIR=str(P/'cache-local')),check=True)
 b=out.read_bytes();shoff=struct.unpack_from('<I',b,32)[0];ents,n,ns=struct.unpack_from('<HHH',b,46);sh=[struct.unpack_from('<10I',b,shoff+i*ents)for i in range(n)];ss=sh[ns];names=b[ss[4]:ss[4]+ss[5]];ro=next(r for r in sh if names[r[0]:].split(b'\0')[0]==b'.rodata');data=b[ro[4]:ro[4]+ro[5]];values=struct.unpack('<'+'I'*len(fields),data);result=dict(zip(fields,values));(P/'offsets.json').write_text(json.dumps(result,indent=2)+'\n');return result

def install(m):
 # Exact existing all-common-entry scalar hooks, plus authenticated new hooks.
 native={'play':0x800f9ea8,'all_key_off':0x800fc1c8,'pause':0x800f9e54,'resume':0x800fa064,'volume':0x800fbe08,'stop':0x800fb898,'close':0x800f72b4}
 sites=[(0x80054b2c,'play'),(0x80054afc,'all_key_off'),(0x80054cc0,'pause'),(0x80054ca8,'resume')]+[(a,'volume')for a in[0x80054184,0x800545c0,0x80054af4,0x80054bd0,0x80054dc8]]+[(a,'stop')for a in[0x80054190,0x800545cc,0x80054dd4]]+[(a,'close')for a in[0x8005419c,0x800545d8,0x80054de0]]
 for a,n in sites:
  assert m.code[a]==0xc000000|((native[n]>>2)&0x3ffffff);m.code[a]=0xc000000|((m.sy['srwf_psf_'+n]>>2)&0x3ffffff)
 for a,sym,w0,w1 in[(0x800fabb0,'srwf_native_tick_tail',0x3c018015,0xac2001ec),(0x800ff4c0,'srwf_native_alloc_exit',0x03e00008,0x316200ff)]:
  assert(m.code[a],m.code[a+4])==(w0,w1);m.code[a]=0x8000000|((m.sy[sym]>>2)&0x3ffffff);m.code[a+4]=0
 for hook in m.meta['new_scalar_hooks']:
  a=hook['address'];assert m.code[a]==hook['preimage']
  if 'delay'in hook:assert m.code[a+4]==hook['delay']
  m.code[a]=hook['replacement']

def fixture(m):
 original_fixture(m)
 m.put(0x8012d010,1);m.put(0x80145158,0x1f801100);m.put(0x8012cfdc,0x1f801c00);m.put(0x8012d0a8,0);m.put(0x801512b8,1,1)
 m.put(0x80150a78,0,2);m.put(0x80150a7a,1,2);m.put(0x801501ec,0);m.put(0x801501f0,1)
 m.put(0x8015130c,0x1000);m.put(0x80151300,1,2);m.put(0x8012d0bc,1);m.put(0x8012d0c0,0xffffffff);m.put(0x8012d0c4,TAB);m.put(TAB,0x1000);m.put(TAB+4,0x100)
 for v in range(24):m.put(REC+54*v+16,0xffff,2)
 for ch in range(16):m.put(CTX+96+2*ch,127,2)
 marker=bytes.fromhex('7051455300000001006007a120040200ff2f0000')+b'SFTR'+bytes([2,9,0,0xa7^9])
 for i,b in enumerate(marker):m.put(0x801a0008+i,b,1)

def boot(build,align,ofs):
 m=RRVM(build)
 for name,expected in m.meta['source_sha256'].items():
  path=ROOT/name
  if D in path.parents and 'converter'not in path.parts and path.is_file():assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,('stale linked glue',name)
 m.offsets=ofs;install(m);assert m.call('srwf_psf_init',align=align,limit=100000000)==1;fixture(m);m.cold_preplay=m.clone()
 # Original fixture patches the same allocator return; retain exact observer.
 assert m.call('srwf_psf_play',(0,1,1),align=align,limit=50000000)>=-2147483648
 assert m.lpr()['bound']==1 and m.lpr()['record']==9 and m.diag()['bound']==1,(m.lpr(),m.diag(),m.get(m.sy['trial_fault']))
 return m

def live_ids(m):
 n=m.sy['native'];return {v:m.get(n+m.offsets['n.notes']+v*m.offsets['token.size']+8,8)for v in range(24)if m.get(n+m.offsets['n.valid']+v,1)}
def invoke_io(m,kind,args,align):
 context=m.get(m.sy['player']+m.offsets['io.context']);entry=m.get(m.sy['player']+m.offsets['io.'+kind]);return m.call(entry,(context,*args),align=0,limit=10000000)
def inject_rr0(m,align):
 plans=json.loads((D/'converter/generated/shared-plans.original.json').read_text());note=next(n for n in plans['first']['notes']if n['region_id']==0);event=0x80615000
 for i in range(24):m.put(event+i,0,1)
 m.put(event,note['tick']);m.put(event+4,note['duration']);m.put(event+12,2048,2);m.put(event+14,0,2)
 # SFL_NOTE=1 in the checked public enum.
 m.put(event+16,1,1)
 for offset,key in[(17,'channel'),(18,'key'),(19,'velocity'),(20,'program'),(21,'sample_id')]:m.put(event+offset,note[key],1)
 id=m.get(m.sy['native']+m.offsets['n.last_note'])+1;generation=m.diag()['generation']
 assert invoke_io(m,'on',(generation,id,event),align)==0,('on',m.diag(),m.lpr())
 tracked=[v for v in range(24)if m.slot(v,'s.tracked',1)];assert len(tracked)==1
 v=tracked[0];assert m.slot(v,'s.phase',1)==1 and live_ids(m)[v]==id
 assert m.call('lpr_set_bound',(0,),align=0)==0
 return v,id

def assert_retained(m):
 assert m.get(0x801512a9,1)==1 and m.get(TAB)==0x1000 and m.diag()['bound']==1 and m.adapter('pinned',1)==1,('not retained',m.diag(),m.adapter('unknown_force',1))
def quiet(m,align):
 for _ in range(4):m.advance(16000);m.tick(align)
def pump_main(m,align):
 # Actual MAIN Close retry pumps deferred allocator work before its native Close.
 m.call('srwf_psf_close',(0,),align=align)

def stop_close(m,align):
 m.call('srwf_psf_stop',(0,),align=align);assert m.lpr()['bound']==0
 m.call('srwf_psf_close',(0,),align=align);assert m.diag()['seq_closed']==1,('seqclose',m.diag(),m.get(m.sy['trial_fault']))
 before=m.native_counts.get(0x80101738,0);m.call('srwf_psf_vab_close',(1,),align=align);assert m.diag()['vab_deferred']==1 and m.native_counts.get(0x80101738,0)==before
 assert_retained(m)
def focused(base,align,replay=True):
 rows=[]
 # Real normal source onset path precedes focused original source-event injection.
 m=base.clone();before=len(m.spu.onsets);v,id=inject_rr0(m,align);generation=m.diag()['generation'];invoke_io(m,'off',(generation,id),align)
 assert live_ids(m).get(v)==id and m.slot(v,'s.gate_requested',1)==1
 m.tick(align);assert m.adapter('consumed')==1 and m.slot(v,'s.phase',1)==2 and len(m.spu.onsets)>before
 m.advance(16000);m.spu.endx|=1<<v;m.call('rrd_service',align=0);assert m.adapter('releases')==1 and v not in live_ids(m)
 rows.append(dict(case='musical_gate_exact_normal_flush_natural_ENDX',sp_mod8=align,consumed=m.adapter('consumed'),native_release=m.adapter('releases')))
 # Pause is explicit force, never a deferred musical gate.
 m=base.clone();v,id=inject_rr0(m,align);m.call('lpr_set_bound',(1,),align=0);steps=m.lpr()['source_steps'];m.call('srwf_psf_pause',(0,),align=align);assert not live_ids(m) and m.adapter('forces')>0;assert_retained(m);m.tick(align);assert m.lpr()['source_steps']==steps
 rows.append(dict(case='pause_force_bypasses_natural_wait',sp_mod8=align,forces=m.adapter('forces')))
 # Actual native Stop -> sequence Close -> immediately guarded native VAB Close.
 m=base.clone();v,id=inject_rr0(m,align);stop_close(m,align);calls=m.diag()['service_calls'];quiet(m,align)
 assert_retained(m);assert m.native_counts.get(0x80101738,0)==0; pump_main(m,align)
 assert m.diag()['service_calls']>calls and m.diag()['vab_closed']==1 and m.get(0x801512a9,1)==0 and m.get(TAB)==0x80001000 and m.get(0x80151300,2)==0
 assert m.diag()['bound']==0 and m.get(m.sy['player']+m.offsets['selected.pinned'],1)==0
 rows.append(dict(case='Stop_SeqClose_immediateVabClose_deferred_then_actual_free',sp_mod8=align,native_free_calls=m.native_counts.get(0x80101738,0),service_after_stopped=True))
 m=base.clone();v,id=inject_rr0(m,align);stop_close(m,align);quiet(m,align);m.put(0x8012d010,2);pump_main(m,align);assert_retained(m);assert not m.diag()['vab_closed'];m.put(0x8012d010,1);pump_main(m,align);assert m.diag()['bound']==0 and m.get(0x801512a9,1)==0
 rows.append(dict(case='MAIN_allocator_busy_defers_then_checked_retry_frees',sp_mod8=align))
 m=base.clone();v,id=inject_rr0(m,align);stop_close(m,align);m.spu.env_override[v]=1;quiet(m,align);pump_main(m,align);assert_retained(m);del m.spu.env_override[v];quiet(m,align);pump_main(m,align);assert m.diag()['bound']==0 and m.get(0x801512a9,1)==0
 rows.append(dict(case='nonzero_native_ENVX_holds_then_zero_allows_MAIN_free',sp_mod8=align))
 # Stopped timer: explicit Stop/Close return; bank cannot become quiet by ENDX alone.
 m=base.clone();m.timer_stationary=0x4321;v,id=inject_rr0(m,align);stop_close(m,align);quiet(m,align);assert_retained(m);assert not m.diag()['vab_closed']
 rows.append(dict(case='stationary_COUNT_force_bounded_bank_held',sp_mod8=align,services=m.diag()['service_calls']))
 # Repeated Stop/Close must retry owned cleanup despite a historical fault.
 m=base.clone();v,id=inject_rr0(m,align);m.put(REC+54*v+30,1,2);old=m.native_counts.get(0x800f72b4,0);m.call('srwf_psf_close',(0,),align=align);assert m.native_counts.get(0x800f72b4,0)==old and m.diag()['seq_closed']==0;assert_retained(m)
 m.put(REC+54*v+30,0,2);m.call('srwf_psf_close',(0,),align=align);assert m.diag()['seq_closed']==1;m.call('srwf_psf_vab_close',(1,),align=align);quiet(m,align);pump_main(m,align);assert m.get(0x801512a9,1)==0 and m.diag()['bound']==0
 rows.append(dict(case='failed_owned_Close_retains_then_retry_closes',sp_mod8=align,historical_fault_preserved=m.lpr()['fault']))
 for mode in ['allocation','header','loaded','guest_counter_base','irq9','deferred_mode','foreign_same_vab']:
  m=base.clone();v,id=inject_rr0(m,align);stop_close(m,align)
  if mode=='allocation':m.put(0x8015130c,0x2000)
  elif mode=='header':m.put(0x801511ec,H+16)
  elif mode=='loaded':m.put(0x801512a9,2,1)
  elif mode=='guest_counter_base':m.put(0x80145158,0x1f801110)
  elif mode=='irq9':m.spu.spucnt|=0x40
  elif mode=='deferred_mode':m.put(0x8012d0a8,1)
  else:
   foreign=23 if v!=23 else 22;m.put(REC+54*foreign+16,4,2);m.put(REC+54*foreign+24,1,2);m.put(REC+54*foreign+29,1,1)
  free_before=m.native_counts.get(0x80101738,0);quiet(m,align);pump_main(m,align);assert m.native_counts.get(0x80101738,0)==free_before and m.diag()['bound']==1 and m.adapter('pinned',1)==1
  if mode not in ('guest_counter_base','irq9','deferred_mode'):assert m.diag()['fault']and m.adapter('unknown_force',1)
  # Restoring an observed changed identity must not clear the held latch.
  if mode=='allocation':m.put(0x8015130c,0x1000)
  elif mode=='header':m.put(0x801511ec,H)
  elif mode=='loaded':m.put(0x801512a9,1,1)
  elif mode=='foreign_same_vab':m.put(REC+54*foreign+29,0,1)
  elif mode=='irq9':m.spu.spucnt&=~0x40
  elif mode=='deferred_mode':m.put(0x8012d0a8,0)
  else:m.put(0x80145158,0x1f801100)
  quiet(m,align);pump_main(m,align);assert m.native_counts.get(0x80101738,0)==free_before and m.diag()['bound']==1
  rows.append(dict(case='observed_'+mode+'_mismatch_no_free_no_ABA_recovery',sp_mod8=align))
 # Real original foreign same-VAB assignment -> ordinary Flush -> owner Stop
 # must remain in lifetime history even after its native live indicator clears.
 m=base.clone();v,id=inject_rr0(m,align);stop_close(m,align);fc=0x80616000;m.put(0x80150208,fc);m.put(fc+0x26,1,1)
 for ch in range(16):m.put(fc+96+2*ch,127,2)
 mask=m.call('f_native_keyon',(4,1,0,36,127,64),align=align);assert mask>0 and not mask&(mask-1);foreign=mask.bit_length()-1
 m.tick(align);assert any(vv==foreign for _,vv in m.spu.onsets);m.call('f_native_stop',(4,),align=align);assert m.get(REC+54*foreign+29,1)==0
 quiet(m,align);pump_main(m,align);assert_retained(m);assert m.adapter('unknown_force',1)and not m.diag()['vab_closed']
 rows.append(dict(case='actual_foreign_sameVAB_KeyOn_Stop_history_holds_bank',sp_mod8=align))
 # Foreign same-bank history must also re-arm a logically released but still
 # loaded Stop-only bank; a zero native live indicator is not a safe shortcut.
 m=base.clone();v,id=inject_rr0(m,align);m.call('srwf_psf_stop',(0,),align=align);quiet(m,align);assert m.diag()['bound']==0 and m.get(0x801512a9,1)==1
 fc=0x80616000;m.put(0x80150208,fc);m.put(fc+0x26,1,1)
 for ch in range(16):m.put(fc+96+2*ch,127,2)
 mask=m.call('f_native_keyon',(4,1,0,36,127,64),align=align);assert mask>0;m.tick(align);m.call('f_native_stop',(4,),align=align);assert m.diag()['bound']==1 and m.adapter('unknown_force',1)
 m.call('srwf_psf_close',(0,),align=align);m.call('srwf_psf_vab_close',(1,),align=align);quiet(m,align);pump_main(m,align);assert_retained(m)
 rows.append(dict(case='foreign_sameVAB_after_Stop_quiet_rearms_retained_allocation',sp_mod8=align))
 # Pending replay/new bank selection must not invalidate the old release epoch.
 m=base.clone();v,id=inject_rr0(m,align);stop_close(m,align);session=m.get(m.sy['session']);epoch=m.bytes(m.get(m.sy['native']+m.offsets['n.epochs']),m.offsets['epoch.size']);ns=m.get(m.sy['native']+m.offsets['n.session'])
 m.call('srwf_psf_play',(0,1,1),align=align,limit=10000000);assert m.get(m.sy['session'])==session and m.bytes(m.get(m.sy['native']+m.offsets['n.epochs']),m.offsets['epoch.size'])==epoch and m.get(m.sy['native']+m.offsets['n.session'])==ns,('pending Play invalidated held epoch',m.diag())
 assert_retained(m);quiet(m,align);assert_retained(m);pump_main(m,align);assert m.diag()['bound']==0 and m.get(0x801512a9,1)==0
 rows.append(dict(case='pending_Play_rejected_without_epoch_mutation_then_quiet_free',sp_mod8=align))
 if align==0 and replay:
  # Stop-only replay keeps the existing VAB allocation, but must first reject
  # an early new session without destroying the captured release epochs.
  m=base.clone();v,id=inject_rr0(m,align);m.call('srwf_psf_stop',(0,),align=align);session=m.get(m.sy['session']);epoch=m.bytes(m.get(m.sy['native']+m.offsets['n.epochs']),m.offsets['epoch.size'])
  m.call('srwf_psf_play',(0,1,1),align=align,limit=10000000);assert m.get(m.sy['session'])==session and m.bytes(m.get(m.sy['native']+m.offsets['n.epochs']),m.offsets['epoch.size'])==epoch;assert_retained(m)
  quiet(m,align);assert m.diag()['bound']==0 and m.get(0x801512a9,1)==1 and m.native_counts.get(0x80101738,0)==0 and m.get(m.sy['player']+m.offsets['selected.pinned'],1)==0
  m.call('srwf_psf_play',(0,1,1),align=align,limit=50000000);assert m.lpr()['bound']==1 and m.diag()['bound']==1 and m.diag()['session']==session+1 and m.diag()['generation']==2 and m.get(0x801512a9,1)==1,(m.lpr(),m.diag())
  rows.append(dict(case='Stop_only_early_Play_preserves_epoch_then_quiet_sameVAB_replay',sp_mod8=align,second_session=m.diag()['session']))
 # Actual original VAB-open refuses the occupied retained ID, preventing supported
 # free/reallocate ABA while loaded flag remains1. No synthetic driver stub here.
 m=base.clone();m.put(0x8012d010,1);before=(m.get(0x801512a9,1),m.get(0x8015130c),m.get(0x801511ec));assert m.call(0x80101b38,(0x80630000,1),align=align)==-1;assert before==(m.get(0x801512a9,1),m.get(0x8015130c),m.get(0x801511ec))
 rows.append(dict(case='actual_occupied_VAB_open_rejects_reuse',sp_mod8=align))
 return rows

def prebind_foreign(base):
 m=base.cold_preplay.clone();fc=0x80616000;m.put(0x80150208,fc);m.put(fc+0x26,1,1)
 for ch in range(16):m.put(fc+96+2*ch,127,2)
 mask=m.call('f_native_keyon',(4,1,0,36,127,64),align=0);assert mask>0;foreign=mask.bit_length()-1;m.tick(0);assert any(v==foreign for _,v in m.spu.onsets)
 m.call('f_native_stop',(4,),align=0);assert m.get(REC+54*foreign+29,1)==0
 m.call('srwf_psf_play',(0,1,1),align=0,limit=50000000);assert m.lpr()['bound']==0 and m.diag()['bound']==1 and m.diag()['fault']==1 and m.adapter('unknown_force',1)
 before=m.native_counts.get(0x80101738,0);m.call('srwf_psf_vab_close',(1,),align=0);quiet(m,0);pump_main(m,0);assert_retained(m);assert m.native_counts.get(0x80101738,0)==before
 return dict(case='actual_foreign_sameVAB_KeyOn_Stop_before_bind_refuses_and_retains',sp_mod8=0)

def prebind_native_generation(base):
 # This is a fresh actual cold-init branch, before ANY RRD bind. Upgrade only
 # the test-oracle methods when running an interactive development process.
 m=base.cold_preplay.clone();m.__class__=RRVM;m.spu.__class__=SPU
 if not hasattr(m,'peripheral'):m.peripheral={};m.dma_event=False;m.bios_events=[]
 m._rbg_address=0
 m.put(0x8012d0bc,4);m.put(0x8012d0c0,3);m.put(0x8012d0c4,TAB);m.put(0x8012d010,1)
 for i in range(20):m.put(TAB+8*i,0);m.put(TAB+8*i+4,0)
 m.put(TAB,0x80001010);m.put(TAB+4,0x7eff0);m.put(0x801512a9,0,1);m.put(0x80151300,0,2)
 G=D/'converter/generated';vh=(G/'staged.vh').read_bytes();body=(G/'samples.adpcm').read_bytes();hp=0x80630000;bp=0x80650000
 for i,b in enumerate(vh):m.put(hp+i,b,1)
 for i,b in enumerate(body):m.put(bp+i,b,1)
 def transfer():
  assert m.call(0x801022f8,(bp,len(body),1),align=0,limit=1000000)==1 and m.get(0x801512a9,1)==1
  assert m.call(0x80102578,(0,),align=0,limit=1000000)==1
 assert m.call('srwf_psf_vab_open',(hp,1),align=0,limit=1000000)==1 and m.get(0x801512a9,1)==2;transfer()
 old_address=m.get(0x8015130c);old_header=m.get(0x801511ec);generation=m.rbg()['generation'][1]
 assert old_address==0x1010 and old_header==hp
 fc=0x80616000;m.put(0x80150208,fc);m.put(fc+0x26,1,1)
 for ch in range(16):m.put(fc+96+2*ch,127,2)
 mask=m.call('f_native_keyon',(4,1,0,36,127,64),align=0);assert mask>0;foreign=mask.bit_length()-1;m.tick(0);assert any(v==foreign for _,v in m.spu.onsets)
 m.call('f_native_stop',(4,),align=0);m.call('f_native_close',(4,),align=0);assert m.get(REC+54*foreign+29,1)==0
 assert m.rbg()['poison_mask']&2;m.call('srwf_psf_vab_close',(1,),align=0);assert m.get(0x801512a9,1)==1 and m.rbg()['pending_mask']&2
 opens=m.native_counts.get(0x80101b38,0);assert m.call('srwf_psf_vab_open',(hp,1),align=0)==-1;assert m.native_counts.get(0x80101b38,0)==opens
 session=m.get(m.sy['session']);m.call('srwf_psf_play',(0,1,1),align=0,limit=1000000);assert m.get(m.sy['session'])==session and m.diag()['bound']==0
 quiet(m,0);assert m.get(0x801512a9,1)==1 and m.rbg()['generation'][1]==generation and m.native_counts.get(0x80101738,0)==0
 # The retry pumps MAIN free first, then actual original Head reallocates SAME
 # physicaladdress/header tuple. Generation, not tuple inequality, resets history.
 assert m.call('srwf_psf_vab_open',(hp,1),align=0,limit=1000000)==1
 rb=m.rbg();assert rb['generation'][1]==generation+1 and not rb['poison_mask']&2 and not rb['historical_mask'][1]and not rb['pending_mask']&2
 assert m.native_counts.get(0x80101738,0)==1 and m.get(0x8015130c)==old_address and m.get(0x801511ec)==old_header and m.get(0x801512a9,1)==2;transfer()
 m.call('srwf_psf_play',(0,1,1),align=0,limit=50000000);assert m.lpr()['bound']==1 and m.diag()['bound']==1 and m.diag()['native_generation']==generation+1 and not m.adapter('unknown_force',1),(m.lpr(),m.diag(),m.rbg())
 for _ in range(8):m.tick(0)
 assert m.lpr()['source_steps']==66 and not m.lpr()['fault']and not m.diag()['fault']
 return dict(case='generic_native_Close_actual_free_sameID_sameTuple_reallocation_transfer_then_RRD_bind',sp_mod8=0,old_generation=generation,new_generation=rb['generation'][1],native_free_calls=rb['free_calls'],native_completed=rb['completed'],same_allocation_address_and_header=True,actual_original_OpenHead_BodyPartly_TransCompleted=True,synthetic_DMA_completion_BIOS_events=len(m.bios_events))

def write_report(m,rows):
 report=dict(status='PASS_CHANGED_RR0_LINKED_RESIDENT_FOCUSED',resident_sha256=m.meta['resident_sha256'],elf_sha256=m.meta['elf_sha256'],candidate_identity=m.meta['candidate_identity'],cases=rows,case_count=len(rows),stack_alignments=[0,4],native_original_instructions=True,changed_glue_executed=True,actual_normal_tick_hook=True,ordinary_flush_exact_emit_hooks=True,initial_source_steps=m.lpr()['source_steps'],initial_native_keyons=m.native_counts.get(0x800fea48,0),synthetic_counter_unit='one supplied master tick per interpreted instruction plus explicit advances; not core cycles',source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [P/'test_resident.py',D/'src/common_runtime.c',D/'src/common_entry.c',D/'src/layer_strict.c',D/'src/rr0_resident_glue.c',D/'src/rr0_native_adapter.c']},limits=['Actual final linked compact9 resident+authenticated original native KeyOn/allocator/Flush/Stop/SeqClose/VABfree/open instructions.','Synthetic8MiB RAM, VAB lookup/allocator geometry, BIOS critical/event completion endpoints and pending-SPU/DMA oracle; no actual DMA bytes/audio/sample decoder.','Focused RR0 uses a source-derived eligible event through actual strict callback after normal source-start onsets; not whole-song native playback.','No unobserved hostile host/config/allocation ABA proof; occupied original VAB-open path is tested.','No GUI/media/install/ROM export/upload/production adoption; no DuckStation timing/WCET/audio acceptance.'])
 (P/'resident-tests.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in('source_sha256','cases')},indent=2))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,default=D/'build-compact9-final');ap.add_argument('--boot-only',action='store_true');args=ap.parse_args();ofs=offsets(args.build)
 m=boot(args.build.resolve(),4,ofs);print('CHANGED_RR0_BOOT_PASS',m.lpr(),m.diag(),flush=True)
 if args.boot_only:
  (P/'boot-check.json').write_text(json.dumps(dict(status='PASS_CHANGED_COMPACT9_LINKED_BOOT',resident_sha256=m.meta['resident_sha256'],calls=m.calls,diagnostics=m.diag(),limits=['Synthetic8MiBRAM/SPU/BIOS critical endpoints','Actual changed resident+original native instructions; no emulator/audio timing acceptance']),indent=2)+'\n');return
 for i in range(8):m.tick()
 assert m.lpr()['source_steps']==66 and m.lpr()['fault']==0 and m.native_counts.get(0x800fea48,0)>0,(m.lpr(),m.diag())
 print('NORMAL_SOURCE_ONSETS_PASS',m.lpr(),m.native_counts,flush=True)
 rows=[]
 for align in(0,4):rows.extend(focused(m,align));print('ALIGNMENT_PASS',align,flush=True)
 rows.append(prebind_foreign(m));print('PREBIND_FOREIGN_PASS',flush=True)
 rows.append(prebind_native_generation(m));print('GENERATION_REUSE_PASS',flush=True)
 write_report(m,rows)

if __name__=='__main__':main()
