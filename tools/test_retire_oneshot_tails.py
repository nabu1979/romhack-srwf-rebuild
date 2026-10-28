import unittest,hashlib
from spu_adpcm import encode_oneshot,encode_loop
from retire_oneshot_tails import repair
class RepairTests(unittest.TestCase):
 def fixture(self):
  one,_=encode_oneshot([1000]*40,1024);old=one[:-15]+bytes([7])+one[-14:]
  loop,_=encode_loop(list(range(56)),0,56,1024)
  samples=[dict(sample_id=0,bank_offset=0,adpcm_size=len(old),sha256=hashlib.sha256(old).hexdigest(),source_geometry=[0,0,0,0,'off']),dict(sample_id=1,bank_offset=len(old),adpcm_size=len(loop),sha256=hashlib.sha256(loop).hexdigest(),source_geometry=[0,0,0,0,'forward'])]
  return old+loop,samples,len(old),one
 def test_one_flag_only_and_loop_unchanged(self):
  b,s,n,one=self.fixture();new,c=repair(b,s);self.assertEqual(new[:n],one);self.assertEqual(new[n:],b[n:]);self.assertEqual(len(c),1);self.assertTrue(c[0]['decoded_pcm_equal'])
 def test_hash_guard(self):
  b,s,_,_=self.fixture();s[0]['sha256']='wrong'
  with self.assertRaises(ValueError):repair(b,s)
 def test_repeat_repair_rejected(self):
  b,s,n,_=self.fixture();new,_=repair(b,s);s[0]['sha256']=hashlib.sha256(new[:n]).hexdigest()
  with self.assertRaises(ValueError):repair(new,s)
 def test_gap_guard(self):
  b,s,_,_=self.fixture();s[1]['bank_offset']+=16
  with self.assertRaises(ValueError):repair(b,s)
if __name__=='__main__':unittest.main()
