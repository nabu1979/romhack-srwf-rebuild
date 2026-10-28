import unittest,struct
from compact_trial_score import *
class CompactTests(unittest.TestCase):
 def fixture(self):return dict(ppqn=480,loop_start_tick=20,end_tick=100,tempos=[dict(delta_ticks=100,microseconds_per_quarter=500000)],notes=[dict(tick=20,event_order=1,bank=0,channel=2,key=60,velocity=99,program=4,sample_id=3,spu_pitch_register=4096,duration=90)],controls_and_flow=[dict(tick=20,event_order=0,type='controller',channel=2,controller=1,value=108),dict(tick=30,event_order=2,type='bend',channel=2,value=-20)])
 def test_roundtrip(self):
  e=self.fixture();h,r=decode(encode(e));self.assertEqual(r,canonical(e));self.assertEqual(h['loop_start_tick'],20);self.assertEqual(r[1]['type'],'controller')
 def test_vlq(self):
  for x in [0,127,128,16383,16384,0xffffffff]:self.assertEqual(unvlq(vlq(x),0),(x,len(vlq(x))))
 def test_truncation(self):
  b=encode(self.fixture())
  for n in range(len(b)):
   with self.assertRaises(ValueError):decode(b[:n])
 def test_overflow(self):
  with self.assertRaises(ValueError):unvlq(bytes([255]*5+[0]),0)
 def test_bank(self):
  e=self.fixture();e['notes'][0]['bank']=1
  with self.assertRaises(ValueError):encode(e)
 def test_unknown_event(self):
  e=self.fixture();e['controls_and_flow'].append(dict(tick=1,event_order=9,type='pressure'))
  with self.assertRaises(ValueError):encode(e)
 def test_trailing(self):
  with self.assertRaises(ValueError):decode(encode(self.fixture())+b'\0')
if __name__=='__main__':unittest.main()
