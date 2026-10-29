"""Hash-locked descriptor-only prefix; no historical link objects or core."""
from pathlib import Path
import importlib.util,json,struct
from suite import A,ROOT,sha,verify_original,verify_cache,save
ORIGINAL_ROOT='/workspace/scratch/879b949cdddc'
def replace_once(text,old,new):
 if text.count(old)!=1:raise ValueError('locked generator boundary changed: '+old)
 return text.replace(old,new)
def canonical_assembly(data,out,workspace=ROOT):
 text=data.decode()
 for i in range(65):text=text.replace(str(Path(out)/f'metadata-{i}.bin'),str(Path(workspace)/f'srwf-recovery/private/astra-common-converter/runtime_lfo_bridge/generated/record-{i}.bin'))
 return text.replace(str(workspace),ORIGINAL_ROOT).encode()
def verify_generated(out,lock):
 rows=[]
 for name in ('all65_assets.c','streams.S'):
  data=(out/name).read_bytes();normalized=canonical_assembly(data,out)if name=='streams.S'else data
  if sha(normalized)!=lock['golden']['descriptor_sha256'][name]:raise ValueError('descriptor differs beyond workspace paths: '+name)
  rows.append(dict(name=name,bytes=len(data),sha256=sha(data),canonical_sha256=sha(normalized)))
 return rows

def generate(out,lock):
 raw=verify_original('BGM.BIN',lock);driver=verify_original('SDDRVS.TSK',lock);cache=verify_cache(lock)
 out=Path(out).resolve()
 if out.exists():raise ValueError('fresh descriptor directory required')
 old=A/'all65-resident-audit/measure.py';text=old.read_text();boundary="flags=['-target'"
 if text.count(boundary)!=1:raise ValueError('descriptor-only prefix boundary')
 text=text[:text.index(boundary)]
 changes=[("BATCH=P.parent/'common-candidate-batch-v3'","BATCH=P.parent/'common-candidate-batch-v4'"),("s+='struct slr_pool measured_lfo_pool;","s+='const unsigned char measured_index_table_reservation[640]={0};\\nstruct slr_pool measured_lfo_pool;"),("G=P/'generated'","G=CURRENT_OUT"),("sidecar=BRIDGE/'generated'/f'record-{rec}.bin'","sidecar=CURRENT_OUT/f'metadata-{rec}.bin'")]
 for oldpart,newpart in changes:text=replace_once(text,oldpart,newpart)
 for oldpart,newpart in [('technical_songs[64]','technical_songs[65]'),('technical_songs,64','technical_songs,65'),('technical_assets[64]','technical_assets[65]'),('i<64','i<65')]:text=replace_once(text,oldpart,newpart)
 out.mkdir(parents=True)
 path=A/'runtime_lfo_bridge/metadata.py';spec=importlib.util.spec_from_file_location('current_source_metadata',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 for i in range(65):
  q=A/f'common-candidate-batch-v4/record-{i}';start,end,_,_=struct.unpack_from('>4I',raw,i*16)
  _,data=module.build(raw[start:end],driver,json.loads((q/'shared-plans.json').read_text()),json.loads((q/'instruments.json').read_text())['samples'],json.loads((q/'disabled-lfo-proofs.json').read_text()))
  if sha(data)!=lock['golden']['source_metadata_sha256'][i]:raise ValueError('source sidecar differs: '+str(i))
  (out/f'metadata-{i}.bin').write_bytes(data)
 # The synthetic __file__ establishes unchanged workspace-relative source
 # lookup. That old script is NOT imported/executed; only its locked prefix is.
 exec(compile(text,str(old)+'::<current-descriptor-prefix>','exec'),dict(__file__=str(A/'all65-disc-layout/measure_full65.py'),__name__='current_descriptor_prefix',CURRENT_OUT=out))
 proof=dict(status='PASS_CURRENT_DESCRIPTOR_CANONICAL_EQUIVALENCE',descriptors=verify_generated(out,lock),cache_records_checked=len(cache),source_metadata_cases=65,old_compiled_objects_or_game_binaries_used=False)
 save(out/'descriptor-proof.json',proof);return out,proof
