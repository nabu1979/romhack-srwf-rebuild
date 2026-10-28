import copy,hashlib,struct,unittest
from layer_vab import build
from ss_layer_plan import plan
from test_ss_layer_plan import seq,note,bank,region
class LayerVab(unittest.TestCase):
 def fixture(self):
  p=plan(seq([note(0)]),bank([region(10,0,127),region(42,0,127)]));data=bytes([0,1])+bytes(14)
  samples=[dict(sample_id=0,bank_offset=0,adpcm_size=16,sha256=hashlib.sha256(data).hexdigest())]
  return p,samples,data,{0:(1,2),1:(3,4)},7
 def test_shared_pcm_distinct_envelopes_and_programs(self):
  args=self.fixture();vh,r=build(*args);base=32+128*16
  self.assertEqual((r['programs'],r['samples'],r['tones']),(2,1,2))
  self.assertEqual(struct.unpack_from('<4H',vh,base+16),(1,2,0,1));self.assertEqual(struct.unpack_from('<4H',vh,base+512+16),(3,4,1,1))
 def test_region_reverb_only(self):
  a=self.fixture();dry,_=build(*a);wet,_=build(*a,reverb_regions=[1]);self.assertEqual([i for i,(x,y)in enumerate(zip(dry,wet))if x!=y],[32+128*16+512+1])
 def test_missing_region_envelope_refuses(self):
  a=list(self.fixture());a[3]={0:(1,2)}
  with self.assertRaises(ValueError):build(*a)
 def test_overlapping_native_tones_refuse(self):
  a=list(self.fixture());a[0]=copy.deepcopy(a[0]);a[0]['native_programs'][0]['region_ids']=[0,1];a[0]['regions'][1]['lane']=0
  with self.assertRaises(ValueError):build(*a)
 def test_missing_or_wrong_note_program_refuses(self):
  a=list(self.fixture());a[0]=copy.deepcopy(a[0]);a[0]['native_programs']=a[0]['native_programs'][:1]
  with self.assertRaises(ValueError):build(*a)
  for key,value in [('native_program',0),('sample_id',9),('channel',5),('key',128)]:
   a=list(self.fixture());a[0]=copy.deepcopy(a[0]);a[0]['notes'][1][key]=value
   with self.subTest(key=key),self.assertRaises(ValueError):build(*a)
 def test_hash_and_bounds_refuse(self):
  a=list(self.fixture());a[2]=bytes(16)
  with self.assertRaises(ValueError):build(*a)
  a=list(self.fixture());a[3][0]=(65536,0)
  with self.assertRaises(ValueError):build(*a)
if __name__=='__main__':unittest.main()
