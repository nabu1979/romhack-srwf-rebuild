"""Original Flush MMIO model; no actual game playback or media mutation."""
import contextlib,io,json
from pathlib import Path
P=Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0,str(P/'tools'))
s=(P/'tools/verify_psf_reverb_contract.py').read_text();ns={'__name__':'audit','__file__':str(P/'tools/verify_psf_reverb_contract.py')}
with contextlib.redirect_stdout(io.StringIO()):exec(compile(s,'reverb_native_repro','exec'),ns)
m=ns['m'];k=ns['k'];writes=ns['writes'];out=[]
for i in range(2):
 # svs_apply stores same shadow ADSR and ORs 0x35 unconditionally.
 m.put(0x80150fc0+8,0x27ff,2);m.put(0x80150fc0+10,0xd02b,2);m.put(0x80150fa0,m.get(0x80150fa0,1)|0x35,1)
 writes.clear();r=k.execute(0x800fdcc8,[]);ww=[(a,z,v&((1<<(8*z))-1)) for a,z,v in writes];adsr=[x for x in ww if x[0] in ('0x1f801c08','0x1f801c0a')];assert adsr==[('0x1f801c08',2,0x27ff),('0x1f801c0a',2,0xd02b)];out.append({'pass':i+1,'adsr':adsr,'steps':r['steps']})
(P/'private/playing_v003/duplicate_adsr_flush_repro.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
