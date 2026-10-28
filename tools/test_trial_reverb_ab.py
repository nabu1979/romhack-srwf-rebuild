import unittest,struct
import test_trial_vab
from trial_vab import build
from trial_reverb_ab import patch
class ReverbABTests(unittest.TestCase):
 def fixture(self):
  e,i,d,p=test_trial_vab.VabTests().fixture();i['instruments'][0]['regions'][0]['region_offset']=44
  vh,r=build(e,i,d,p,0);s={'regions':[{'program':0,'region_offset':44,'routing':{'effect_input_select':1,'effect_input_mix_level':5}}]}
  return vh,i,s,r['program_map']
 def test_only_mode_bytes(self):
  f=self.fixture();b,r=patch(*f);self.assertEqual([i for i,(a,c)in enumerate(zip(f[0],b))if a!=c],[2081,2593]);self.assertTrue(all(b[i]==4 for i in [2081,2593]));self.assertTrue(r['source_send_levels_collapsed_to_binary'])
 def test_dry(self):
  vh,i,s,m=self.fixture();s['regions'][0]['routing']['effect_input_mix_level']=0;b,r=patch(vh,i,s,m);self.assertEqual(b,vh);self.assertEqual(r['changes'],[])
 def test_unknown_bus(self):
  vh,i,s,m=self.fixture();s['regions'][0]['routing']['effect_input_select']=2
  with self.assertRaises(ValueError):patch(vh,i,s,m)
 def test_identity(self):
  vh,i,s,m=self.fixture();b=bytearray(vh);b[2080+6]=3
  with self.assertRaises(ValueError):patch(b,i,s,m)
 def test_already_patched(self):
  vh,i,s,m=self.fixture();b,_=patch(vh,i,s,m)
  with self.assertRaises(ValueError):patch(b,i,s,m)
if __name__=='__main__':unittest.main()
