import unittest
from ss_layer_plan import plan,plan_loop_carry

def region(offset,lo,hi,pcm=100):return dict(region_offset=offset,key_low=lo,key_high=hi,valid=True,sample_relative_offset=pcm,pcm_bits=8,pcm_frames=100,loop_start_frames=0,loop_mode='off',sample_in_bounds=True,unity_key=60)
def bank(rs):return {'instrument_count':1,'instruments':[{'program':0,'pitchbend_range':2,'regions':rs}]}
def note(order,key=60):return {'event_order':order,'program':0,'channel':0,'key':key,'velocity':100,'tick':1,'duration':20,'bank':0}
def seq(notes,events=[]):return dict(status='validated_end',notes=notes,events=events)
class Layers(unittest.TestCase):
 def test_overlap_expands_shared_pcm_distinct_regions(self):
  x=plan(seq([note(0)]),bank([region(10,0,127),region(42,0,127)]));self.assertEqual(len(x['notes']),2);self.assertEqual(len(x['samples']),1);self.assertEqual([n['region_id']for n in x['notes']],[0,1]);self.assertEqual([n['native_program']for n in x['notes']],[0,1])
 def test_disjoint_preserves_single_native_program(self):
  x=plan(seq([note(0)]),bank([region(10,0,59),region(42,60,127)]));self.assertEqual(len(x['native_programs']),1);self.assertEqual(len(x['notes']),1)
 def test_invalid_program_retains_previous(self):
  n=note(1);n['program']=15;x=plan(seq([n],[dict(event_order=0,type='program',channel=0,value=15)]),bank([region(10,0,127)]));self.assertEqual(x['notes'][0]['program'],0)
 def test_no_match_not_substitute(self):self.assertEqual(plan(seq([note(0,100)]),bank([region(10,0,60)]))['notes'],[])
 def test_bank_change_refused(self):
  with self.assertRaises(ValueError):plan(seq([],[dict(event_order=0,type='controller',channel=0,controller=32,value=1)]),bank([]))
 def test_partial_parse_refused(self):
  x=seq([]);x['status']='unsupported'
  with self.assertRaises(ValueError):plan(x,bank([]))
 def test_loop_carries_program_state(self):
  b=bank([region(10,0,127)]);b['instrument_count']=2;b['instruments'].append(dict(program=1,pitchbend_range=2,regions=[region(42,0,127,200)]))
  q=seq([note(1)],[dict(event_order=0,type='loop_start'),dict(event_order=2,type='program',channel=0,value=1),dict(event_order=3,type='loop_end')]);q['status']='validated_first_loop'
  x=plan_loop_carry(q,b);self.assertEqual(x['first']['notes'][0]['program'],0);self.assertEqual(x['loop']['notes'][0]['program'],1)
 def test_silent_note_uses_carried_program_not_first_traversal_metadata(self):
  b=bank([region(10,0,60)]);b['instrument_count']=2;b['instruments'].append(dict(program=1,pitchbend_range=2,regions=[region(42,61,127,200)]))
  n=note(2,67);n['program']=1
  events=[dict(event_order=0,type='program',channel=0,value=1),dict(event_order=1,type='loop_start'),dict(event_order=3,type='program',channel=0,value=0),dict(event_order=4,type='loop_end')]
  q=seq([n],events);q['status']='validated_first_loop'
  x=plan_loop_carry(q,b);self.assertEqual(x['first']['notes'][0]['program'],1)
  self.assertEqual(x['loop']['silent_notes'][0]['program'],0);self.assertEqual(n['program'],1)
 def test_bad_initial_program(self):
  with self.assertRaises(ValueError):plan(seq([]),bank([]),[1]*16)
 def test_layer_limit(self):
  with self.assertRaises(ValueError):plan(seq([note(0)]),bank([region(i,0,127)for i in range(33)]))
if __name__=='__main__':unittest.main()
