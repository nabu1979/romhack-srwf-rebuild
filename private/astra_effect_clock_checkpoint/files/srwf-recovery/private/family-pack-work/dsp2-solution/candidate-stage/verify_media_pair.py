"""Compare saved matrix/dry diagnostics sector-for-sector, no media mutation."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
m=D/'media-matrix-v2';d=D/'media-dry-v1';a=json.loads((m/'validation.json').read_text());b=json.loads((d/'validation.json').read_text());
def need(x,msg):
 if not x:raise ValueError(msg)
need(a['layout']==b['layout'] and a['technical_mapping']==b['technical_mapping'] and a['vh_sha256']==b['vh_sha256'] and a['vb_sha256']==b['vb_sha256'],'pair metadata')
files=[m/'SRWF_DSP2_matrix_diagnostic.bin',d/'SRWF_DSP2_dry_diagnostic.bin'];hashes=[hashlib.sha256(),hashlib.sha256()];ranges=[tuple(a['layout']['fcore_extent']),(214264,214413)];counts=[0,0];outside=[]
with files[0].open('rb') as x,files[1].open('rb') as y:
 for lba in range(a['output_bytes']//2352):
  p=x.read(2352);q=y.read(2352);need(len(p)==len(q)==2352,'short raw');hashes[0].update(p);hashes[1].update(q)
  if p!=q:
   matches=[j for j,(lo,hi) in enumerate(ranges) if lo<=lba<hi]
   if not matches:outside.append(lba)
   else:counts[matches[0]]+=1
 need(not x.read(1) and not y.read(1),'trailing data')
need([h.hexdigest()for h in hashes]==[a['output_sha256'],b['output_sha256']],'media hashes')
need(not outside and all(counts),'difference outside resident/wrapper owned extents')
r={'status':'PASS_PAIR_SECTOR_DIFFERENCES_RESIDENT_AND_WRAPPER_ONLY','matrix_sha256':hashes[0].hexdigest(),'dry_sha256':hashes[1].hexdigest(),'changed_sector_counts':{'resident':counts[0],'loader_wrapper':counts[1]},'outside_owned_extents':outside,'score_vab_archive_identical':True,'remaining_disc_including_cdda_identical':True,'limits':['Same score/VAB/media bytes do not imply same sound','Modes deliberately choose different resident start policy','Not actual playback acceptance']};(D/'pair-sector-comparison.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
