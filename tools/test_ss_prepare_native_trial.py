import unittest
from fractions import Fraction
from ss_prepare_native_trial import retime,round_fraction
from compact_trial_score import encode,decode,canonical
from ss_native_timing_fit import native_phase_seconds
from ss_reference_envelope import advance,attenuation_gain
class Tests(unittest.TestCase):
 def test_rational_rounding(self):
  self.assertEqual([round_fraction(Fraction(n,2))for n in [1,3,5,7]],[0,2,2,4])
 def test_segment_crossing_and_equal_tick_order(self):
  e=dict(ppqn=480,loop_start_tick=480,end_tick=960,tempos=[dict(delta_ticks=480,microseconds_per_quarter=331491),dict(delta_ticks=480,microseconds_per_quarter=377358)],notes=[dict(tick=470,duration=30,event_order=3,channel=0,key=60,velocity=100,program=0,sample_id=0,spu_pitch_register=4096,bank=0)],controls_and_flow=[dict(tick=470,event_order=2,type='controller',channel=0,controller=7,value=90),dict(tick=470,event_order=4,type='bend',channel=0,value=64)])
  r,frame=retime(e);header,rows=decode(encode(r));self.assertEqual(rows,canonical(r));self.assertEqual(header['ppqn'],44100);self.assertEqual(r['notes'][0]['duration'],frame(500)-frame(470));self.assertEqual([x['type']for x in rows if x['tick']==frame(470)],['controller','note','bend']);self.assertTrue(all(x['value']==1000000 for x in rows if x['type']=='tempo'));self.assertEqual(e['ppqn'],480)
 def test_fast_native_phase_against_scalar(self):
  for raw,scale,attack,db in [(16,0,True,0),(18,0,False,60),(6,0,False,20)]:
   level=640 if attack else 0;target=float(attenuation_gain(0))*10**(-db/20)
   for i in range(1,1000000):
    level=advance(level,raw,scale,attack,i)
    if (attack and level==0)or(not attack and float(attenuation_gain(level))<=target):break
   else:self.fail('scalar reference bound')
   self.assertEqual(native_phase_seconds(raw,scale,attack,db),i/44100)
if __name__=='__main__':unittest.main()
