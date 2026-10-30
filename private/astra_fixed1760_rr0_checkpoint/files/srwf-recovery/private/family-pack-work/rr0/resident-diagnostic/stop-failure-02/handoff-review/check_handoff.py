from pathlib import Path
import hashlib,json,sys
P=Path(__file__).resolve().parent;D=P.parents[1];R=D.parent
prov=json.loads((R/'official-source-provenance.json').read_text());sp=R/'private-official-source/spu.cpp';h=next(x['sha256']for x in prov['files']if x['file']=='spu.cpp');assert hashlib.sha256(sp.read_bytes()).hexdigest()==h
sys.path.insert(0,str(D/'tests'));from test_resident import RRVM,install,fixture
m=RRVM(D/'failure-01/build-compact9-envx');install(m);fixture(m)
mask=m.call('f_native_keyon',(0,1,0,36,127,64),align=0);v=mask.bit_length()-1;m.call(0x800fdcc8,align=0)
repeat_written=any(a==0x1f801c0e+16*v for a,_,_ in m.spu.io)
assert not repeat_written
# Control-only pinned KeyOn + SampleVoice model, no original sample bytes.
def simulate(loop_start):
 old=0x100;new=0x200;current=new;repeat=old;has=False;delay=4;counter=3<<12;reads=[]
 for sample in range(1,25):
  if not has:
   if delay:delay-=1;continue
   reads.append((sample,current));has=True
   if loop_start:repeat=current
  counter+=0x3fff
  if counter>>12>=28:
   counter-=28<<12;has=False;current+=2
   # Synthetic one-block loop sample with repeat flag set.
   current=repeat&~1
 return reads
bad=simulate(False);good=simulate(True)
assert all(a==0x200 for t,a in bad if t<=8)
assert any(t>8 and a==0x100 for t,a in bad)
assert all(a==0x200 for _,a in good)
r={'status':'POSITIVE_HANDOFF_CONDITIONAL_ON_NEW_SAMPLE_ADDRESS_CONFINEMENT','core_revision':prov['revision'],'spu_sha256':h,'native_original_hash_verified':True,'native_flush_sets_start_but_not_repeat':not repeat_written,'unsafe_repeat_counterexample_first_old_bank_read_after_new_KON':next(t for t,a in bad if a==0x100),'new_loop_start_confined_model_passes':True,'limits':['Synthetic control-flow model and authenticated native instruction probe; not actual foreign bank sample content','No ROM/disassembly/sample/audio export; no GUI/media/state operations']}
(P/'handoff-checks.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
