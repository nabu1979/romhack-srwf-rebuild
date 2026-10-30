"""Private authenticated native/BIOS helper instructions, synthetic memory only.
No game/BIOS byte payload is written to output. Not cycle-accurate execution.
"""
from pathlib import Path
import sys,struct,json,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parents[5]
REPO=ROOT/'srwf-recovery/repo'
sys.path[:0]=[str(REPO/'tools'),str(REPO/'private/timer_irq_census')]
from test_psf_resident_loader import Machine,words
from census import census,SHA
exe=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
b=exe.read_bytes();assert hashlib.sha256(b).hexdigest()==SHA
bios=ROOT/'srwf-recovery/private/runtime-prerequisites/bios/scph7000.bin';bb=bios.read_bytes()
BSHA='e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28'
assert hashlib.sha256(bb).hexdigest()==BSHA
configs=[(0,1,0x10,0x11,0x1000,0x1001,0x1010,0x1011),(0,1,0x3456,0xffff)]
rows=[]
for label,raw,start,end,load_offset,ptr,entry in (
 ('native',b,0x8010f73c,0x8010f8a8,0x80010000-2048,0x80145154,(0x8010f73c,0x8010f7d8,0x8010f874)),
 ('bios7000',bb,0x15f8,0x1794,-0xfb00,0x6d40,(0x15f8,0x16ac,0x175c))):
 code=words(raw[start-load_offset:end-load_offset],start)
 def run(pc,idx,target=0x3456,mode=0):
  m=Machine(code,pc,[0]*32);m.r[4]=0xf2000000|idx;m.r[5]=target;m.r[6]=mode;m.r[31]=0x80001000
  for i in range(6):m.put(ptr+4*i,struct.unpack_from('<I',raw,ptr+4*i-load_offset)[0])
  for a in range(0x1f801100,0x1f801130,4):m.put(a,0xaaaa5555)
  for _ in range(1000):
   if m.pc==0x80001000:break
   m.step()
  else:raise AssertionError('helper did not return')
  assert not m.load_hazards
  return m
 for idx in range(4):
  for mode in configs[0]:
   for target in configs[1]:
    m=run(entry[0],idx,target,mode)
    if idx<3:
     assert len(m.writes)==3
     assert m.writes[0]==(0x1f801104+idx*16,2,0)
     assert m.writes[1]==(0x1f801108+idx*16,2,target)
     assert m.writes[2][0:2]==(0x1f801104+idx*16,2)
    else:assert not m.writes
    rows.append(dict(image=label,helper='SetRCnt',index=idx,mode=mode,target=target,passed=True))
  m=run(entry[2],idx);assert m.writes==([(0x1f801100+idx*16,2,0)]if idx<3 else [])
  rows.append(dict(image=label,helper='ResetRCnt',index=idx,passed=True))
  m=run(entry[1],idx);assert not m.writes and m.r[2]==(0x5555 if idx<3 else 0)
  rows.append(dict(image=label,helper='GetRCnt',index=idx,passed=True))
# Local ROM B0 table contains the known API entries. No live RAM export.
assert [struct.unpack_from('<I',bb,o)[0]for o in range(0x1037c,0x10390,4)]==[0x15f8,0x16ac,0x16e4,0x1728,0x175c]
fresh=census(b);None # Census stays in memory; no new unrelated census output.
old=json.loads((REPO/'private/timer_irq_census/census.json').read_text());assert fresh==old
r=dict(status='PASS_AUTHENTICATED_NATIVE_AND_BIOS_COUNTER_APIS_SYNTHETIC_ONLY',case_count=len(rows),
 original_exe_sha256=SHA,bios_sha256=BSHA,known_SetRCnt='MODE=0 -> TARGET=argument -> generated MODE; no COUNT forward write',
 known_ResetRCnt='COUNT=0 for indices0..2; index3 rejected',known_GetRCnt='read-only; index3 rejected',
 fresh_main_census_equal=True,mmio_candidates=len(fresh['mmio_candidates']),direct_helper_calls=len(fresh['direct_call_candidates']),
 limitations=fresh['limitations']+['BIOS API bodies checked, not an exhaustive BIOS/overlay/indirect writer proof','Memory-model execution does not prove physical IO timing'],cases=rows)
(P/'original-api-tests.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:v for k,v in r.items()if k!='cases'},indent=2))

mainwords=struct.unpack('<%dI'%((len(b)-2048)//4),b[2048:])
refs=[0x80010000+4*i for i,w in enumerate(mainwords) if w>>26 in (33,35,37,41,43) and (w&65535)==0x5158]
assert refs==[0x8010f758,0x8010f7c0,0x8010f7ec,0x8010f888]
prov=json.loads((P.parent.parent/'official-source-provenance.json').read_text())
assert prov['revision']=='dd4a0eb77'
for item in prov['files']:
 assert hashlib.sha256((P.parent.parent/'private-official-source'/item['file']).read_bytes()).hexdigest()==item['sha256']
summary=dict(status='PASS_SCOPED_AUTHENTICATED_API_DOMAIN',api_cases=len(rows),original_exe_sha256=SHA,bios_sha256=BSHA,core_revision=prov['revision'],official_source_hashes_verified=len(prov['files']),counter_base_low_immediate_reference_addresses=[hex(x)for x in refs],reference_scope='all aligned main-image load/store words with low immediate 0x5158; matches two SetRCnt, one GetRCnt and one ResetRCnt accesses; NOT arbitrary-pointer or overlay coverage',normal_route_writer_completeness='explicit launch assumption; not proved by this scan')
(P/'source-qualification.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
