"""Bounded pending-command preservation and automatic dispatch after quiet."""
from pathlib import Path
import hashlib
import json
import struct
import sys
P=Path(__file__).resolve().parent;D=P.parents[2]
sys.path.insert(0,str(D/'main-pump-03/tests'))
import test_main_pump as h
t=h.t;r=h.r;MAIN=0x80054308;COMMAND=0x0300194d


def control(q):
 read=q.get(r.C+0x14)
 return dict(count=q.get(r.C+0x149,1),read=read,write=q.get(r.C+0x10),word=q.get(read),
             state=q.get(r.C+0x14b,1),master=[q.get(r.C+0x144,2),q.get(r.C+0x146,2)],
             native_control_sha256=hashlib.sha256(q.bytes(r.C,0x180)).hexdigest())


def observe(q):
 counts=dict(body=0,volume=0)
 def hook(name):
  def f(m):counts[name]+=1;m.step()
  return f
 q.hooks[0x80054310]=hook('body');q.hooks[0x80054bd0]=hook('volume')
 return counts


def enqueue(q):
 assert q.call(r.QUEUE,(COMMAND,),align=4)==1
 assert control(q)['count']==1 and control(q)['word']==COMMAND


def blocked(q,counts,n=5):
 before=control(q);start=dict(counts);free=q.native_counts.get(0x80101738,0)
 for i in range(n):
  q.hi=0x13579bdf;q.lo=0x2468ace0;q.r[3]=0x1234abcd
  assert q.call(MAIN,align=(i%2)*4)==0
  assert (q.hi,q.lo,q.r[3],q.irq)==(0x13579bdf,0x2468ace0,0x1234abcd,1)
 assert control(q)==before and counts==start and q.native_counts.get(0x80101738,0)==free
 return dict(before=before,after=control(q),native_body_entries=counts['body']-start['body'],
             native_volume_calls=counts['volume']-start['volume'],lifetime=h.snapshot(q))


def cases(base):
 rows=[]
 # Physically quiet but allocator busy: ring must survive without any caller retry.
 q=h.stopped(base);q.put(0x8012d010,0);counts=observe(q);enqueue(q)
 saved=blocked(q,counts);q.put(0x8012d010,1);beforefree=q.native_counts.get(0x80101738,0)
 q.call(MAIN,align=4);after=control(q)
 assert after['count']==0 and after['read']==saved['before']['read']+4 and after['master']==[25,77]
 assert counts==dict(body=1,volume=1) and q.get(0x801512a9,1)==0 and not q.adapter('pinned',1)
 assert q.native_counts.get(0x80101738,0)==beforefree+1
 q.call(MAIN,align=4);assert counts==dict(body=2,volume=1)
 rows.append(dict(case='busy0_preserves_same_queued_type3_then_busy1_MAIN_frees_dispatches_once_without_retry',blocked=saved,after=after,counts=counts,lifetime=h.snapshot(q)))
 # Before physical quiet: MAIN alone must not consume the command. Only the
 # existing ordinary IRQ/tails establish readiness; next regular MAIN progresses.
 q=base.clone();r.ingress_fixture(q);t.stop_close(q,4);counts=observe(q);enqueue(q)
 saved=blocked(q,counts,3)
 for _ in range(6):
  q.advance(16000);q.tick(4);q.call(MAIN,align=4)
  if control(q)['count']==0:break
 assert control(q)['count']==0 and counts['volume']==1 and counts['body']==1
 assert q.native_counts.get(0x80101738,0)==1 and not q.adapter('pinned',1)
 rows.append(dict(case='physical_pending_preserves_queue_then_ordinary_IRQ_quiet_MAIN_dispatches_same_command',blocked=saved,after=control(q),counts=counts,lifetime=h.snapshot(q)))
 # Stopped COUNT is not time proof even after hardware/model releases are quiet.
 q=h.stopped(base,True);counts=observe(q);enqueue(q);saved=blocked(q,counts,8)
 assert q.get(0x801512a9,1)==1 and q.adapter('pinned',1)
 rows.append(dict(case='stationaryCOUNT_preserves_queue_and_bank_no_native_dispatch',blocked=saved))
 # Generic native-bank pending also blocks with no selected RRD sidecar.
 q=base.cold_preplay.clone();r.ingress_fixture(q);q.timer_stationary=q.ticks&65535
 q.call('srwf_psf_vab_close',(1,),align=4)
 assert q.rbg()['pending_mask'] and not q.diag()['bound']
 counts=observe(q);enqueue(q);saved=blocked(q,counts,6)
 rows.append(dict(case='generic_RBG_pending_no_RRD_preserves_queue',blocked=saved,rbg=q.rbg()))
 return rows


def abi(base):
 rows=[]
 for active in(False,True):
  for align in(0,4):
   a=base.cold_preplay.clone();b=a.clone()
   for q in(a,b):
    r.ingress_fixture(q)
    if active:q.call(r.QUEUE,(0x0501007f,),align=align)
   for address in(0x80054308,0x8005430c):b.code[address]=struct.unpack_from('<I',b.original,address-0x80010000+2048)[0]
   for q in(a,b):q.hi=0x13579bdf;q.lo=0x2468ace0;q.call(MAIN,align=align)
   assert (a.r[2],a.r[3],a.hi,a.lo,a.irq)==(b.r[2],b.r[3],b.hi,b.lo,b.irq)
   assert a.r[16:24]==b.r[16:24] and a.r[28:31]==b.r[28:31]
   ar=bytearray(a.ram);br=bytearray(b.ram)
   for data in(ar,br):
    data[0x7f0000:]=bytes(0x10000);off=a.sy['rmp_diagnostics']-0x80000000;data[off:off+28]=bytes(28)
   assert ar==br
   rows.append(dict(active_type5=active,sp_mod8=align,hi=a.hi,lo=a.lo,native_RAM_sha256=hashlib.sha256(ar).hexdigest(),
                    pumped_instructions=a.calls[-1]['instructions'],original_instructions=b.calls[-1]['instructions']))
 return rows


def run(base,m,out):
 rows=cases(m);abirows=abi(base)
 result=dict(status='PASS_PENDING_QUEUE_GATE_AUTOMATIC_MAIN_DISPATCH',resident_sha256=base.meta['resident_sha256'],
             cases=rows,abi_cases=abirows,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             limits=['Actual linked09a9 core, actual command enqueue/original MAIN/native Stop/Close/VabClose/Flush; controlled queued type3 volume parameter0x0300194D, not an actual archive/CD load model.',
                     'While blocked, native body and volume call counts0, command count/readptr/word and entire native control hash unchanged. No queued command reissue/helper/APIretry after initial setup.',
                     'Synthetic RAM/native fixtures/SPU/timer endpoints; no GUI/audio/WCET/media/export claim.'])
 (out/'queue-gate.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],rows,abirows,flush=True)
 old=D/'stop-failure-02/quiet-fix/tests';sys.path.insert(0,str(old))
 import quiet_cases as c
 import ui_fade_completion as u
 target=out/'quiet18';target.mkdir(exist_ok=True);c.P=target;u.P=target
 regression=c.run(base)
 return result,regression
