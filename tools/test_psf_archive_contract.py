"""BGM duplicated-index / loader arithmetic regression; native Partly bytecode
executes in the synthetic MIPS model with explicit SPU I/O stubs, not gameplay.
Private original inputs are never embedded in this test source.
"""
import unittest,struct,json
from pathlib import Path
from test_psf_resident_loader import Machine
from psf_trial_archive import embedded_index_patch
ROOT=Path(__file__).resolve().parent.parent

def load_requests(table,record,entry=45):
 start,end=struct.unpack_from('<II',table,entry*8);length=end-start+4
 absolute=start+entry*8;prefix=absolute%2048;pending=length+prefix
 first=min(pending,0x30000);pending-=first
 header_end=struct.unpack_from('<I',record,4)[0]+4
 available=first-prefix-header_end;requests=[]
 if pending:
  request=available&~127;requests.append(request);carry=available-request
  while pending:
   n=min(pending,0x2f800);pending-=n;available=carry+n
   request=(available&~127) if pending else ((available+127)&~127)
   requests.append(request);carry=available-request
 else:requests.append((available+127)&~127)
 return dict(record_length=length,prefix=prefix,header_end=header_end,requests=requests)

def actual_partly(exe,vb_size,requests):
 base=0x80010000;code={base+i:struct.unpack_from('<I',exe,2048+i)[0]for i in range(0,len(exe)-2048,4)}
 m=Machine(code,0x801022f8)
 # Source runtime data, not fake success returns from native Partly itself.
 for i,b in enumerate(exe[2048:]):m.put(base+i,b,1)
 m.put(0x801512a9,2,1);m.put(0x801512c4,vb_size);m.put(0x8015130c,0x173f0);m.put(0x8012da4c,0);m.put(0x8012da50,0xffff,2)
 results=[]
 for requested in requests:
  m.pc=0x801022f8;m.next_pc=m.pc+4;m.r[29]=0x801fff00;m.r[31]=0x80002000;m.r[4]=0x801c0000;m.r[5]=requested;m.r[6]=1;n=0
  while m.pc!=0x80002000:
   n+=1
   if n>3000:raise AssertionError('native Partly did not return')
   if m.pc in (0x800f70a8,0x80102488,0x800fea08,0x801024e8):
    result=0x173f0 if m.pc==0x80102488 else (m.r[5] if m.pc==0x801024e8 else 0)
    m.r[2]=result;m.pc=m.r[31];m.next_pc=m.pc+4;m.pending_load=None
   else:m.step()
  result=m.r[2] if m.r[2]<0x80000000 else m.r[2]-0x100000000
  results.append(dict(requested=requested,returned=result,status=m.get(0x801512a9,1),remaining=m.get(0x8012da4c),steps=n))
  if result==-1:break
 return results

class ArchiveContractTests(unittest.TestCase):
 def test_actual_duplicate_index_and_native_transfer(self):
  p=ROOT/'private/inputs/ps-f/files/SLPS_017.27';a=ROOT/'private/title_trial_v001/BGM.BIN'
  if not p.exists() or not a.exists():self.skipTest('private originals/trial absent')
  ex=p.read_bytes();archive=a.read_bytes();tableoff=0x8010ffcc-0x80010000+2048;old=ex[tableoff:tableoff+640];new=archive[:640]
  self.assertEqual([i for i,(x,y)in enumerate(zip(old,new))if x!=y],[364,365,366])
  start=45*8+struct.unpack_from('<I',new,45*8)[0];end=45*8+4+struct.unpack_from('<I',new,45*8+4)[0];record=archive[start:end]
  vb=len(record)-(4+struct.unpack_from('<I',record,4)[0]);self.assertEqual(vb,103536)
  original=(ROOT/'private/inputs/ps-f/files/BGM.BIN').read_bytes()
  self.assertEqual(embedded_index_patch(ex,original,archive),(0x80110138,0xac7f3c,0xaa3f78))
  tampered=bytearray(archive);tampered[0]^=1
  with self.assertRaises(ValueError):embedded_index_patch(ex,original,bytes(tampered))
  before=load_requests(old,record);after=load_requests(new,record)
  self.assertEqual(before['requests'],[179072,71936]);self.assertEqual(after['requests'],[103552])
  bad=actual_partly(ex,vb,before['requests']);good=actual_partly(ex,vb,after['requests'])
  self.assertEqual([x['returned']for x in bad],[1,-1]);self.assertEqual(good[0]['returned'],1);self.assertEqual(good[0]['remaining'],0)
  print(json.dumps(dict(old=before,new=after,old_native=bad,new_native=good,hardware_calls_stubbed=True)))
if __name__=='__main__':unittest.main()
