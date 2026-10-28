import copy,struct,unittest
from pack_trial_score import assess,diagnostic
class PackTests(unittest.TestCase):
 def fixtures(self):
  n=dict(tick=0,duration=10,event_order=1,sample_id=0,spu_pitch_register=4096)
  e=dict(notes=[n,dict(n,tick=10,event_order=2)],controls_and_flow=[dict(type='controller',controller=7,offset=4,tick=0,event_order=0,channel=0,value=100)],tempos=[dict(delta_ticks=20,microseconds_per_quarter=500000)],end_tick=20,loop_start_tick=None,tempo_loop_relative_offset=8)
  i=dict(samples=[dict(bank_offset=0,adpcm_size=32,loop_relative_byte_offset=16)],spu_bank_size=32)
  return e,i
 def test_refusal(self):
  e,i=self.fixtures();r=assess(e,i);self.assertEqual(r['status'],'compile_refused_not_game_ready');self.assertEqual(r['unsupported_event_counts'],{'CC7':1})
 def test_layout(self):
  e,i=self.fixtures();b,events=diagnostic(e,i,(4096,4096,255,31));self.assertEqual(len(b['notes']),48);self.assertEqual(len(b['samples']),8);self.assertEqual(len(b['events']),len(events)*12)
 def test_equal_tick_off_before_on(self):
  e,i=self.fixtures();b,ev=diagnostic(e,i,(1,1,1,1));self.assertEqual([x['op'] for x in ev if x['tick']==10],[2,1])
 def test_zero_duration(self):
  e,i=self.fixtures();e['notes']=e['notes'][:1];e['notes'][0]['duration']=0;b,ev=diagnostic(e,i,(1,1,1,1));self.assertEqual([x['op'] for x in ev if x['tick']==0],[3,1,2])
 def test_reject_duplicate_order(self):
  e,i=self.fixtures();e['notes'][1]['event_order']=1
  with self.assertRaises(ValueError):assess(e,i)
 def test_reject_pitch(self):
  e,i=self.fixtures();e['notes'][0]['spu_pitch_register']=0
  with self.assertRaises(ValueError):assess(e,i)
 def test_stable_source_order(self):
  e,i=self.fixtures();e['notes'][0].update(tick=0,event_order=8);e['notes'][1].update(tick=0,event_order=2);b,ev=diagnostic(e,i,(1,1,1,1));self.assertEqual([x['note'] for x in ev if x['op']==1],[1,0])
if __name__=='__main__':unittest.main(verbosity=2)
