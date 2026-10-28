"""Verify private diagnostic layered conversion against accepted Mio assets.
Reads private originals; writes only metrics/hash metadata. Does not build media.
"""
import argparse,hashlib,json,struct
from pathlib import Path
from compact_trial_score import encode
from ss_convert_layers import convert
ROOT=Path(__file__).resolve().parents[1]
def digest(data):return hashlib.sha256(data).hexdigest()
def verify(mio_package,accepted_archive):
 raw=(ROOT/'private/inputs/ss-f/files/BGM.BIN').read_bytes()
 data,ins,events,plan=convert(raw,31)
 olddata=(mio_package/'samples.adpcm').read_bytes()
 oldins=json.loads((mio_package/'instruments.json').read_text())
 oldevents=json.loads((mio_package/'events.json').read_text())
 assert data==olddata,'Mio PCM output changed'
 assert ins['instruments']==oldins['instruments'] and ins['samples']==oldins['samples'],'Mio instruments or sample metadata changed'
 extra={'region_id','layer_index','layer_count','lane','native_program'}
 stripped=[{k:v for k,v in n.items()if k not in extra}for n in events['notes']]
 assert stripped==oldevents['notes'],'Mio note fields changed'
 assert events['controls_and_flow']==oldevents['controls_and_flow'],'Mio control flow changed'
 assert encode(dict(oldevents,notes=stripped))==encode(oldevents),'Mio compact score changed'
 archive=accepted_archive.read_bytes();entry=14*8
 start=entry+struct.unpack_from('<I',archive,entry)[0]
 vb=start+4+struct.unpack_from('<I',archive,start+4)[0]
 assert archive[vb:vb+len(data)]==data,'Accepted battle archive VB differs'
 other,otherins,otherevents,otherplan=convert(raw,26)
 assert len(otherevents['notes'])==3133 and len(other)==96016
 assert len(otherins['samples'])==21 and len(otherplan['native_programs'])==21
 assert all(n['region_id']<len(otherplan['regions']) for n in otherevents['notes'])
 return {'scope':'Private diagnostic first-traversal conversion, not runtime or full-song acceptance',
 'source_sha256':digest(raw),'mio':{'record':31,'notes':len(stripped),'sample_bytes':len(data),'sample_sha256':digest(data),'samples_instruments_note_fields_controls_score_unchanged':True,'accepted_v007_battle_archive_vb_exact':True},
 'multilayer':{'record':26,'source_notes':2733,'layer_notes':3133,'two_layer_source_notes':403,'source_no_matching_region':3,'regions':len(otherplan['regions']),'native_programs':len(otherplan['native_programs']),'samples':len(otherins['samples']),'sample_bytes':len(other),'sample_sha256':digest(other),'title_identity_confirmed':False},
 'limits':['Loop carry not integrated in this converter; first traversal only.','No VAB table/runtime integration for layered score.','Analysis PCM budget is not SPU reservation.','No media or Colab changes.']}
def main():
 p=argparse.ArgumentParser();p.add_argument('--mio-package',type=Path,required=True);p.add_argument('--accepted-archive',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 r=verify(a.mio_package,a.accepted_archive);a.report.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
