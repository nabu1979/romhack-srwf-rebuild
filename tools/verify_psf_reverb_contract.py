"""Read-only original KeyOn/Flush/Stop/SE EON contract, private inputs required.
MMIO is an explicit fake bank, not an audible battle coexistence test.
"""
import sys,json,contextlib,io
from pathlib import Path
P=Path(__file__).resolve().parent.parent
with contextlib.redirect_stdout(io.StringIO()):import verify_psf_native_keyon as k
m=k.m
base=bytes(m.mem)
tones=m.get(0x80151230+4)
tone=tones+23*512
assert m.get(tone+6,1)<=34<=m.get(tone+7,1)
report={'tone_address':hex(tone),'cases':[]}
for mode,seed in [(0,0x555555),(4,0xaaaaaa),(4,0x555555),(0,0xaaaaab)]:
 m.mem[:]=base;m.put(tone+1,mode,1)
 # Restrict selection to voice0; preserve foreign EON bits as sentinels.
 m.put(0x8012d4fc,0xfffffe);m.put(0x80150a90+29,0,1);m.put(0x80150a90+6,0,2)
 m.put(0x80150a84,seed&0xffff,2);m.put(0x80150a86,seed>>16,2)
 before=bytes(m.mem);result=k.execute(0x800fea48,[0,1,23,34,127,64]);after=m.get(0x80150a84,2)|(m.get(0x80150a86,2)<<16)
 assert result['result']==1 and after==(seed|1 if mode else seed&~1)
 diffs=[i for i,(a,b) in enumerate(zip(before,m.mem)) if a!=b]
 report['cases'].append(dict(mode=mode,before_eon=hex(seed),after_eon=hex(after),result=result,changed_ranges_count=len(diffs),foreign_eon_preserved=((after^seed)&~1)==0))
# Same voice reused: mode4 then mode0 uses original clear path.
m.put(tone+1,4,1);k.execute(0x800fea48,[0,1,23,34,127,64]);eon4=m.get(0x80150a84,2)
m.put(tone+1,0,1);k.execute(0x800fea48,[0,1,23,34,127,64]);eon0=m.get(0x80150a84,2)
assert eon4&1 and not eon0&1 and (eon4&~1)==(eon0&~1)
report['reuse_same_voice']={'mode4':hex(eon4),'mode0':hex(eon0),'foreign_preserved':True}
report['limitations']=['Original instruction model; not hardware audio']
(P/'private/reverb_contract_regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
# Execute original Flush with explicit fake SPU register bank, recording all I/O.
rawget=m.get;rawput=m.put;mmio={};writes=[];reads=[]
def get(a,size=4):
 if (a&0x1fffffff)>=0x1f801c00:
  reads.append((hex(a),size));return mmio.get((a,size),0)
 return rawget(a,size)
def put(a,v,size=4):
 if (a&0x1fffffff)>=0x1f801c00:
  writes.append((hex(a),size,v));mmio[(a,size)]=v;return
 rawput(a,v,size)
m.get=get;m.put=put
try:
 report['flush']=k.execute(0x800fdcc8,[])
 report['flush'].update(writes=writes,read_count=len(reads),eon_shadow=hex(m.get(0x80150a84,2)|(m.get(0x80150a86,2)<<16)))
except Exception as e:report['flush']={'blocked':str(e),'pc':hex(m.pc),'writes':writes,'reads':reads[-8:]}
(P/'private/reverb_contract_regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report['flush'],indent=2))
report['flush']['writes']=[(a,s,v&((1<<(8*s))-1)) for a,s,v in writes]
writes.clear();m.put(tone+1,4,1);k.execute(0x800fea48,[0,1,23,34,127,64]);wet=k.execute(0x800fdcc8,[])
writes[:]=[(a,s,v&((1<<(8*s))-1)) for a,s,v in writes]
wet.update(writes=list(writes),eon=hex(m.get(0x80150a84,2)|(m.get(0x80150a86,2)<<16)))
assert (m.get(0x80150a84,2)&1)==1
assert [x for x in writes if int(x[0],16) in (0x1f801d98,0x1f801d9a)]==[('0x1f801d98',2,0xaaab),('0x1f801d9a',2,0xaa)]
# No profile/depth/work address/control/master register writes.
for addr,size,value in writes:
 a=int(addr,16);assert a<0x1f801d80 or a in [0x1f801d88,0x1f801d8a,0x1f801d8c,0x1f801d8e,0x1f801d98,0x1f801d9a,0x1f801d94,0x1f801d96]
report['wet_flush']=wet
writes.clear()
try:
 stop=k.execute(0x800fb898,[0]);stop['eon_after_stop']=hex(m.get(0x80150a84,2)|(m.get(0x80150a86,2)<<16));stop['flush']=k.execute(0x800fdcc8,[]);stop['writes']=[(a,s,v&((1<<(8*s))-1)) for a,s,v in writes];report['stop']=stop
except Exception as e:report['stop']={'blocked':str(e),'pc':hex(m.pc)}
report['limitations']=['Original CPU instructions; CD/SPU transfer hardware stubbed','Flush SPU MMIO fake bank reads0 and logs writes; not hardware audio or tail-decay proof','Restricted voice candidate mask only for controlled test, not game change']
(P/'private/reverb_contract_regression.json').write_text(json.dumps(report,indent=2));print(json.dumps({'wet_flush':wet,'stop':report['stop']},indent=2))
# Original retained SE VAB0, unmodified tone byte; execute utility owner0x21 KeyOn.
try:
 t0=m.get(0x80151230);prog0=m.get(0x801511a8);p=0;compact=m.get(prog0+16*p+8,2);t=t0+512*compact
 lo=m.get(t+6,1);hi=m.get(t+7,1);mode=m.get(t+1,1);key=(lo+hi)//2
 before=m.get(0x80150a84,2)|(m.get(0x80150a86,2)<<16)
 se=k.execute(0x800fea48,[0x21,0,p,key,127,64]);after=m.get(0x80150a84,2)|(m.get(0x80150a86,2)<<16)
 assert se['result']==1 and ((before^after)&~1)==0 and bool(after&1)==bool(mode&4)
 se.update(tone=hex(t),mode=mode,key=key,before=hex(before),after=hex(after),owner=m.get(0x80150a90+16,2),vab=m.get(0x80150a90+24,2));report['original_se_reuse']=se
except Exception as e:report['original_se_reuse']={'blocked':str(e),'pc':hex(m.pc)}
(P/'private/reverb_contract_regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report['original_se_reuse'],indent=2))
