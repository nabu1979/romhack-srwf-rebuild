"""Bounded dry battle-entry audit with private supplied media and original-code model."""
import sys,struct,json,hashlib,argparse
from pathlib import Path
P=Path(__file__).resolve().parent.parent
from psf_trial_archive import embedded_index_patch
a=argparse.ArgumentParser();a.add_argument('--candidate',type=Path,default=P/'private/battle_trial_v005');a.add_argument('--vh',type=Path,default=P/'private/vab_staging/trial.vh');args=a.parse_args();q=args.candidate.resolve();old=(P/'private/inputs/ps-f/files/BGM.BIN').read_bytes();new=(q/'BGM.BIN').read_bytes();exe=(P/'private/inputs/ps-f/files/SLPS_017.27').read_bytes();j=json.loads((q/'resident/build.json').read_text());patch=embedded_index_patch(exe,old,new,14)
assert list(patch) in j['contract']['patches']
assert patch[0]==0x80110040
rows=[]
for i in range(80):
 p=i*8;start=p+struct.unpack_from('<I',old,p)[0];end=p+4+struct.unpack_from('<I',old,p+4)[0];ns=p+struct.unpack_from('<I',new,p)[0];ne=p+4+struct.unpack_from('<I',new,p+4)[0]
 if i!=14:assert (start,end)==(ns,ne) and old[start:end]==new[ns:ne]
 else:
  assert start==ns and end-start==276500 and ne-ns==119476
  vo=ns+struct.unpack_from('<I',new,ns)[0];bo=ns+4+struct.unpack_from('<I',new,ns+4)[0]
  assert new[vo:bo]==args.vh.read_bytes()
  assert new[bo:ne]==(P/'private/title_trial_v004/trial.vb').read_bytes()
  assert ne-bo==103536
  rows.append(dict(entry=i,start=start,old_end=end,new_end=ne,vh=vo,vb=bo,vb_length=ne-bo))
assert (q/'resident/FCORE.BIN').read_bytes()==(P/'private/title_trial_v004/extracted/FCORE.BIN').read_bytes()
# Reuse original instruction model with only selected archive/cue/index parameter substitutions.
s=(P/'tools/verify_psf_native_load.py').read_text();s=s.replace("P=Path(__file__).resolve().parent.parent", "P=Path("+repr(str(P))+")")
s=s.replace("private/title_trial_v002/extracted/BGM.BIN",str(q/"BGM.BIN")).replace('e0f07c227848a01d9505ff33c35a5f6d39f3dc463e03a5e2c9f9058d31b6c384',hashlib.sha256(new).hexdigest()).replace('0x80110138','0x80110040').replace('archive,364','archive,116').replace('49<<16','14<<16')
ns={'__name__':'audit_module','__file__':str(P/'tools/verify_psf_native_load.py')};exec(compile(s,'native_load_parameterized','exec'),ns)
r,m=ns['run'](True)
print(json.dumps(r,indent=2))
assert r['load_state']==2 and r['bank1']==1 and r['vab_size']==103536
assert sum(t['length'] for t in r['transfers'])==103536
assert not r['load_hazards']
out={'patch':patch,'archive':rows,'other_79_records_identical':True,'core_identical_to_v004':True,'native_load':r,'limits':'Original CPU instructions; CD copy/polls and SPU DMA stubs. Not battle game playback.'}
(q/'independent_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
from psf_trial_media import records,both
with (q/'disc.bin').open('rb') as f:
 f.seek(22*2352+24);root=f.read(2048);rr,_=records(root);files={name:rec for _,rec,name in rr}
 artifact={}
 for name,expected in [(b'BGM.BIN;1',new),(b'FCORE.BIN;1',(q/'resident/FCORE.BIN').read_bytes()),(b'SRWFMOD.EXE;1',(q/'resident/SRWFMOD.EXE').read_bytes()),(b'SLPS_017.27;1',exe)]:
  rec=files[name];lba=both(rec,2);length=both(rec,10);b=bytearray()
  for n in range((length+2047)//2048):f.seek((lba+n)*2352+24);b+=f.read(2048)
  b=bytes(b[:length]);assert b==expected;artifact[name.decode()]={'bytes':length,'sha256':hashlib.sha256(b).hexdigest(),'lba':lba}
 out['disc_bin_payload_readback']=artifact
(q/'independent_audit.json').write_text(json.dumps(out,indent=2))
