#!/usr/bin/env python3
"""One explicitly identified entry replacement; paired extents permit a gap.
No original overwritten. Does not choose a cue from a soundtrack label.
"""
import hashlib,json,struct,argparse
from pathlib import Path
SHA='300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb'
SEQ=b'pQES'+struct.pack('>IH',1,96)+(500000).to_bytes(3,'big')+bytes([4,2,0,255,47,0,0])
MARKER=b'SFTR'+bytes([1,31,0,0xa7])
assert len(SEQ)==20

def build(original,entry,vh,vb):
 if hashlib.sha256(original).hexdigest()!=SHA:raise ValueError('exact original BGM')
 table=struct.unpack_from('<I',original)[0]
 if not 0<=entry<table//8:raise ValueError('entry')
 pos=entry*8;start=pos+struct.unpack_from('<I',original,pos)[0];end=pos+4+struct.unpack_from('<I',original,pos+4)[0]
 if vh[:4]!=b'pBAV' or struct.unpack_from('<I',vh,12)[0]!=len(vh)+len(vb):raise ValueError('VAB lengths')
 seq=SEQ+MARKER;new=struct.pack('<II',8+len(seq),4+len(seq)+len(vh))+seq+vh+vb
 if len(new)>end-start:raise ValueError('identified entry too small; no extent relocation implicitly allowed')
 out=bytearray(original);out[start:start+len(new)]=new;struct.pack_into('<I',out,pos+4,start+len(new)-(pos+4))
 # Old trailing bytes stay untouched and outside the new paired extent.
 assert out[:pos+4]==original[:pos+4] and out[pos+8:start]==original[pos+8:start] and out[start+len(new):]==original[start+len(new):]
 return bytes(out),{'entry':entry,'old_extent':[start,end],'new_extent':[start,start+len(new)],'seq_bytes':len(seq),'vh_bytes':len(vh),'vb_bytes':len(vb),'record_sha256':hashlib.sha256(new).hexdigest(),'archive_sha256':hashlib.sha256(out).hexdigest()}

def embedded_index_patch(target, original, trial, entry=45):
 """The game indexes EXE's duplicate table, not the archive header at runtime."""
 if hashlib.sha256(original).hexdigest()!=SHA:raise ValueError('exact original BGM')
 if hashlib.sha256(target).hexdigest()!='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d':raise ValueError('exact original executable')
 table_size=struct.unpack_from('<I',original)[0]
 if table_size!=640 or not 0<=entry<80 or len(trial)!=len(original):raise ValueError('bounded identified title archive')
 table_address=0x8010ffcc;offset=table_address-0x80010000+2048
 if target[offset:offset+table_size]!=original[:table_size]:raise ValueError('EXE/archive duplicate table mismatch')
 word_offset=entry*8+4
 if trial[:word_offset]!=original[:word_offset] or trial[word_offset+4:table_size]!=original[word_offset+4:table_size]:raise ValueError('only selected end word may change')
 old=struct.unpack_from('<I',original,word_offset)[0];new=struct.unpack_from('<I',trial,word_offset)[0]
 if not struct.unpack_from('<I',trial,entry*8)[0]<new<old:raise ValueError('bounded shorter title record')
 return (table_address+word_offset,old,new)

def main():
 p=argparse.ArgumentParser();p.add_argument('--entry',type=int,required=True);p.add_argument('--identity-evidence',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if not a.identity_evidence.strip():raise ValueError('positive cue evidence required')
 root=Path('private');b,r=build((root/'inputs/ps-f/files/BGM.BIN').read_bytes(),a.entry,(root/'vab_staging/trial.vh').read_bytes(),(root/'vab_staging/trial.vb').read_bytes());r['identity_evidence']=a.identity_evidence;r['status']='private trial archive; not game validated'
 with a.out.open('xb')as f:f.write(b)
 a.out.with_suffix(a.out.suffix+'.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
