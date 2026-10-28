import unittest,hashlib,struct
from trial_vab import build
class VabTests(unittest.TestCase):
 def fixture(self):
  data=bytes(16);s=dict(bank_offset=0,adpcm_size=16,sha256=hashlib.sha256(data).hexdigest())
  i=dict(samples=[s],instruments=[dict(regions=[dict(valid=True,key_low=0,key_high=127,sample_id=0)])])
  e=dict(notes=[dict(program=0,channel=1),dict(program=0,channel=2)])
  return e,i,data,dict(records=[dict(sample_id=0,adsr=[0x8fff,0x1fff])])
 def test_geometry(self):
  vh,r=build(*self.fixture(),0);self.assertEqual(len(vh),32+2048+2*512+512);self.assertEqual(struct.unpack_from('<H',vh,18)[0],2);self.assertEqual(struct.unpack_from('<2H',vh,len(vh)-512),(0,2));self.assertEqual(r['program_map'][1]['vab_program'],1)
 def test_hash(self):
  e,i,d,p=self.fixture()
  with self.assertRaises(ValueError):build(e,i,b'1'*16,p,0)
 def test_tone_overlap(self):
  e,i,d,p=self.fixture();i['instruments'][0]['regions']*=2
  with self.assertRaises(ValueError):build(e,i,d,p,0)
 def test_priority(self):
  with self.assertRaises(ValueError):build(*self.fixture(),128)
if __name__=='__main__':unittest.main()
