"""Final diagnostic-only publication/aggregation/ABI instruction tests.
Controlled private flag inputs never create a held-bank authority certificate.
"""
from pathlib import Path
import hashlib
import json
import sys
P=Path(__file__).resolve().parent;D=P.parents[1]
sys.path.insert(0,str(D/'failure-diagnosis'));sys.path.insert(0,str(D/'stop-failure-02'))
import extended as e
import reproduce as r
t=e.t
FIELDS=('sequence','phase','frame','generation','reasons','dirty','tracked','force','state','bank_ready','generic_pending','native_busy','errors','rra_state','consumed','releases')
MAGIC=0x52010000


class ProbeVM(t.RRVM):
 def get(self,a,size=4):
  value=super().get(a,size)
  if getattr(self,'log_probe_io',False) and 0x1f801000<=a&0x1fffffff<0x1f802000:self.probe_io.append((a&0x1fffffff,size,value))
  return value
 def put(self,a,v,size=4):
  if getattr(self,'log_probe_io',False) and a in(self.sy.get('rmp_latest',0),self.sy.get('rmp_last_blocked',0)):
   self.sequence_writes.append((a,v,self.irq))
  return super().put(a,v,size)


def attach(q):
 q.__class__=ProbeVM;q.log_probe_io=True;q.probe_io=[];q.sequence_writes=[]


def read(q,name):
 a=q.sy[name];before=q.get(a);v=[q.get(a+4*i)for i in range(16)];after=q.get(a)
 return dict(zip(FIELDS,v)),bool(before==after and not(before&1) and v[1]&0xfffffffe==MAGIC)


def mainframe(q,align=4):
 attach(q);result=q.call(r.MAIN,align=align)
 latest,valid=read(q,'rmp_latest');last,lastvalid=read(q,'rmp_last_blocked')
 assert valid and latest['phase']==MAGIC|1
 assert all(not irq for _,_,irq in q.sequence_writes)
 return result,latest,last,lastvalid


def controlled(base):
 rows=[];S=base.sy['rrd_sidecar'];O=base.offsets
 for flag in('s.tracked','s.force_pending'):
  for v in range(24):
   q=base.clone();q.put(S+O['a.pinned'],1,1)
   q.put(S+O['a.slots']+v*O['slot.size']+O[flag],1,1)
   _,latest,last,lastvalid=mainframe(q)
   assert latest['dirty']==0 and latest['reasons']==(8 if flag=='s.tracked' else 16)
   assert latest['tracked']==(1<<v if flag=='s.tracked' else 0) and latest['force']==(1<<v if flag=='s.force_pending' else 0)
   assert latest['bank_ready']==0 and latest['sequence']==4 and not lastvalid and not any(last.values())
   rows.append(dict(flag=flag,voice=v,latest=latest))
 q=base.clone();q.put(S+O['a.pinned'],0,1);q.put(S+O['a.unknown_force'],1,1);q.put(S+O['a.failed'],1,1)
 q.put(S+O['a.dirty_mask'],0x555555);q.put(S+O['a.errors'],7);q.put(S+O['a.consumed'],13);q.put(S+O['a.releases'],11)
 q.put(S+O['a.slots']+23*O['slot.size']+O['s.tracked'],1,1);q.put(S+O['a.slots']+O['s.force_pending'],1,1)
 d=q.sy['rrd_diagnostics'];q.put(d+8,2)
 for off in(32,36,44,48):q.put(d+off,1)
 _,latest,_,_=mainframe(q)
 assert latest['reasons']==31 and latest['dirty']==0x555555 and latest['tracked']==0x800000 and latest['force']==1
 assert latest['generation']==2 and latest['state']==54 and latest['rra_state']==6
 assert (latest['errors'],latest['consumed'],latest['releases'])==(7,13,11)
 rows.append(dict(case='combined_private_diagnostic_inputs',latest=latest))
 return rows


def generic(base):
 q=base.clone();q.timer_stationary=0x2222;q.put(0x8012d010,0)
 q.call('srwf_psf_vab_close',(1,),align=4);assert q.rbg()['pending_mask']==2 and not q.diag()['bound']
 result,latest,last,valid=mainframe(q)
 assert result==0 and valid and last['phase']==MAGIC and last['sequence']==2
 assert latest['sequence']==4 and latest['generic_pending']==last['generic_pending']==2
 assert latest['native_busy']==last['native_busy']==0 and latest['reasons']==last['reasons']==1
 firstlast=dict(last)
 q.put(0x8012d010,1)
 result,latest,last,valid=mainframe(q)
 assert result==0 and valid and last['phase']==MAGIC and last['sequence']==4 and latest['native_busy']==1
 # Actual generic quiet/free makes a following frame unblocked; preserve the
 # most recent pre-dispatch blocked snapshot instead of overwriting post phase.
 q.timer_stationary=None
 retained=dict(last)
 for _ in range(8):
  q.advance(16000);q.tick(4);mainframe(q)
  if not q.rbg()['pending_mask']:break
 assert not q.rbg()['pending_mask'] and q.get(0x801512a9,1)==0
 latest,_=read(q,'rmp_latest');last,valid=read(q,'rmp_last_blocked')
 assert valid and last==retained and not latest['generic_pending']
 return dict(first_blocked=firstlast,last_blocked=last,latest_after_real_free=latest)


def deltas(q,before):
 ignore=[(0x7f0000,0x800000)]
 for name,n in(('rmp_diagnostics',28),('rmp_latest',64),('rmp_last_blocked',64)):
  if name in q.sy:ignore.append((q.sy[name]-0x80000000,q.sy[name]-0x80000000+n))
 return [(i,value)for i,value in enumerate(q.ram)if value!=before[i] and not any(lo<=i<hi for lo,hi in ignore)]


def abi(oldbase,newbase):
 rows=[]
 for active in(False,True):
  for align in(0,4):
   a=oldbase.clone();b=newbase.clone()
   for q in(a,b):
    attach(q);r.ingress_fixture(q)
    if active:q.call(r.QUEUE,(0x0501007f,),align=align)
    q.probe_io=[];q.sequence_writes=[];q.hi=0x13579bdf;q.lo=0x2468ace0
   beforea=bytes(a.ram);beforeb=bytes(b.ram)
   a.call(r.MAIN,align=align);b.call(r.MAIN,align=align)
   assert (a.r[2],a.r[3],a.hi,a.lo,a.irq)==(b.r[2],b.r[3],b.hi,b.lo,b.irq)
   assert a.r[16:24]==b.r[16:24] and a.r[28:31]==b.r[28:31]
   da=deltas(a,beforea);db=deltas(b,beforeb);assert da==db,(active,align,da[:10],db[:10])
   assert a.probe_io==b.probe_io and a.spu.io==b.spu.io
   rows.append(dict(active_type5=active,sp_mod8=align,hi=b.hi,lo=b.lo,return_v0=b.r[2],return_v1=b.r[3],
                    non_diagnostic_RAM_delta_bytes=len(db),delta_sha256=hashlib.sha256(json.dumps(db).encode()).hexdigest(),
                    MMIO_read_count=len(b.probe_io),MMIO_write_count=len(b.spu.io)))
 return rows


def run(oldbase):
 global newbase
 build=D/'native-switch-04/final/build-compact9'
 assert hashlib.sha256((build/'FCORE.BIN').read_bytes()).hexdigest()=='f3d8a28828ea4be7cc60d3cb4886e8e2ffdd02cfa1ab1f7e6c3f051289a58258'
 newbase=ProbeVM(build);newbase.offsets=dict(oldbase.offsets);t.install(newbase)
 assert newbase.call('srwf_psf_init',align=4,limit=100000000)==1
 t.fixture(newbase);r.ingress_fixture(newbase)
 rows=controlled(newbase);generics=generic(newbase);abis=abi(oldbase,newbase)
 report=dict(status='PASS_FINAL_DIAGNOSTIC_CAPTURE_MASKS_PHASE_SEQUENCE_ABI_ONLY',resident_sha256=newbase.meta['resident_sha256'],
             controlled_mask_cases=rows,generic_blocked_cases=generics,old09a_vs_final_ABI_cases=abis,
             script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Actual final compact resident init and changed MAIN diagnostics/assembly; no selected-song scan or full65 boot repeated.',
                     'Controlled own-sidecar flags while RRD unbound are diagnostic read inputs, not native bank authority or a reachable production claim.',
                     'Old09a and final core are differently linked: compare exact before/after RAM deltas, excluding ONLY each core diagnostic globals and caller stack; no other state excluded. MMIO traces must match.',
                     'Generic pending/busy0/stationary use actual native close guard and original MAIN. last_blocked publishes onlypre actualblocked return, valid readers requiremagic/equal evensequence.',
                     'Synthetic native RAM/contexts/SPU/timer; no GUI/audio/media/install/repository/export/state change, no behavior fix or GUI-stall cause claimed.'])
 (P/'probe-final.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(rows),abis,flush=True)
 return report
