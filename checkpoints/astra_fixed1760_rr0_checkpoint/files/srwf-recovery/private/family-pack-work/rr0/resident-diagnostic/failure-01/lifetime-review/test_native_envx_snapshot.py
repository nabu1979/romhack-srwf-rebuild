"""Authenticated original ENVX-to-record helper on synthetic RAM/SPU registers.
No code bytes/disassembly or live state is serialized.
"""
from pathlib import Path
import sys,hashlib,json
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
sys.path.insert(0,str(ROOT/'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
rows=[]
for v in range(24):
 for envx in (0,1,0x1234,0x4000,0x7fff):
  m=native_flush.Native();m.put(0x8012cfdc,0x1f801c00);m.put(0x80150a90+54*v+6,0x5678,2)
  m.mmio[(0x1f801c0c+16*v,2)]=envx
  n=m.run(0x800fe638,(v,0x80150a90+54*v+6))
  assert m.get(0x80150a90+54*v+6,2)==envx and not m.io
  rows.append(dict(voice=v,envx=envx,instructions=n,record_plus6_matches_current_envx=True,spu_writes=0))
r=dict(status='PASS_AUTHENTICATED_NATIVE_ENVX_SNAPSHOT_120',cases=len(rows),executable_sha256=hashlib.sha256(native_flush.EXE.read_bytes()).hexdigest(),results=rows,limits=['Original helper instructions, synthetic8MiBRAM/read-onlySPU oracle; not actual audio/core timing','Ordinary Flush passes record+6 pointer to this helper for every configured voice'])
(P/'native-envx-results.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
