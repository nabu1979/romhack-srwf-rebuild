"""Actual linked v007 adapter plus original Flush; MMIO model only."""
import sys,json,struct,contextlib,io
from pathlib import Path
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'tools'))
ns={'__name__':'audit','__file__':str(P/'tools/verify_psf_reverb_contract.py')}
with contextlib.redirect_stdout(io.StringIO()):exec(compile((P/'tools/verify_psf_reverb_contract.py').read_text(),'reverb_repro','exec'),ns)
m=ns['m'];k=ns['k'];writes=ns['writes'];q=P/'private/battle_envelope_v007/resident';j=json.load(open(q/'build.json'));sy=j['symbols'];core=(q/'FCORE.BIN').read_bytes()
for i,w in enumerate(struct.iter_unpack('<I',core)):m.code[0x80200000+4*i]=w[0]
m.mem[0x200000:0x200000+len(core)]=core
A=0x80300000;R=0x80150a90;S=0x80150fc0;D=0x80150fa0
for v in range(24):m.put(D+v,0,1)
assert k.execute(sy['svs_init'],[A,R,54*24,S,16*24,D,24])['result']==0
assert k.execute(sy['svs_generation'],[A,1])['result']==0
for off,val,size in [(29,1,1),(16,0,2),(24,1,2),(20,23,2),(14,34,2),(30,0,2),(42,0,2)]:m.put(R+off,val,size)
a1=0x27ff;a2=0xd02b;m.put(S+8,a1,2);m.put(S+10,a2,2)
out=[]
def claim(note):assert k.execute(sy['svs_claim'],[A,1,0,note,0,1,23,34])['result']==0

def apply_flush(label,note,one,two,expect):
 foreign=bytes(m.mem[(S&0x1fffffff)+16:(S&0x1fffffff)+384]);foreign_dirty=bytes(m.mem[(D&0x1fffffff)+1:(D&0x1fffffff)+24])
 # O32 10-byte by-value svs_values occupies 3 stack argument words.
 r=k.execute(sy['svs_apply'],[A,1,0,note,100|(200<<16),610|(one<<16),two]);assert r['result']==0
 dirty=m.get(D,1);assert dirty==expect,(label,dirty,expect)
 assert bytes(m.mem[(S&0x1fffffff)+16:(S&0x1fffffff)+384])==foreign
 assert bytes(m.mem[(D&0x1fffffff)+1:(D&0x1fffffff)+24])==foreign_dirty
 writes.clear();k.execute(0x800fdcc8,[]);adsr=[(a,z,v&65535)for a,z,v in writes if a in ('0x1f801c08','0x1f801c0a')]
 expected=[]
 if expect&0x10:expected.append(('0x1f801c08',2,one))
 if expect&0x10:expected.append(('0x1f801c0a',2,two))
 assert adsr==expected,(label,adsr,expected);out.append(dict(case=label,dirty=hex(dirty),adsr_mmio=adsr))
claim(1);apply_flush('new_note_identical_values',1,a1,a2,0x35)
apply_flush('same_refresh',1,a1,a2,0x05)
apply_flush('change_adsr1_only',1,a1^1,a2,0x35)
apply_flush('change_adsr2_only',1,a1^1,a2^1,0x35)
m.put(D,0x38,1);apply_flush('preserve_pending_dirty',1,a1^1,a2^1,0x3d)
claim(2);apply_flush('retrigger_same_values',2,a1^1,a2^1,0x35)
report={'cases':out,'actual_linked_candidate':j['contract']['aux_sha256'],'foreign_shadow_dirty_unchanged':True,'limitations':['Original native Flush and actual linked C adapter CPU model; fake MMIO; not game audio','Caller supplies tested valid original ownership record and generation']}
(P/'private/battle_envelope_v007/independent_adsr_mmio.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
