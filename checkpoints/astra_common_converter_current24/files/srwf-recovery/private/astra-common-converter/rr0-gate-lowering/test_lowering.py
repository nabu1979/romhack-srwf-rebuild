import copy,unittest,math
from rr0_gate_lowering import TargetContract,sample_bound,compile_gates

def note(order,tick,duration=10,key=60,region=0,ch=0,layer=0,count=1):
 return dict(event_order=order,tick=tick,duration=duration,key=key,channel=ch,region_id=region,layer_index=layer,layer_count=count,program=0,sample_id=0,velocity=100,native_program=0)
def fixture(notes,steady=None,end=2000,loop=100):
 region=dict(key_low=60,key_high=60,loop_mode='off',pcm_frames=28,source_program=0,sample_id=0)
 def p(ns):return dict(notes=copy.deepcopy(ns),silent_notes=[],controls_and_flow=[],regions=[region],samples=[{}],native_programs=[{}])
 plans=dict(first=p(notes),loop=p(steady)if steady is not None else None,loop_start_event_order=0)
 cert={0:dict(key=60,envelope=dict(attack=31,decay1=0,decay2=0,release=0,decay_level=0,hold=False,loop_start_link=False),terminal_flags=1,hardware_pitch_lfo_depth=0,hardware_amp_lfo_depth=0,software_peg=0,software_plfo=0,portamento=0,decoded_frames=56,pitch=1024)}
 return plans,cert,dict(loop_start_tick=loop if steady is not None else None,end_tick=end,max_increment=549,contract=TargetContract(735,0))

class Tests(unittest.TestCase):
 def test_known_bounds_and_margin(self):
  for frames,pitch,expected in [(4452,2048,(13,234,651)),(3780,1024,(21,378,315))]:
   b=sample_bound(frames,pitch,549,TargetContract(735,0));self.assertEqual((b['minimum_callback_gap'],b['duration_ticks'],b['remaining_margin_after_declared_displacement_samples']),expected)
   b1=sample_bound(frames,pitch,549,TargetContract(735,735));self.assertEqual(b1['minimum_callback_gap'],expected[0]+1)
   self.assertEqual(sample_bound(frames,pitch,549,TargetContract(735,0,1))['minimum_callback_gap'],expected[0]+1)
 def test_bound_exhaustive_target_batch_phase_and_gate_residual(self):
  # Exact existing target batching. Sweep all88 reachable source-fraction phases,
  # every note position within its first callback, and all550 Q8 overshoots including initial0.
  cases=0
  for frames,pitch in [(4452,2048),(3780,1024)]:
   for extra in (0,1,2):
    b=sample_bound(frames,pitch,549,TargetContract(735,0,extra));D=b['duration_ticks'];K=b['minimum_callback_gap']
    for phase in range(88):
     f=phase*60;which=[]
     for cb in range(K+4):
      f+=44100;n=f//5280;f%=5280;which += [cb]*n
     first=which.count(0)
     for position in range(first):
      for residual in range(-549,1):
       n=math.ceil((D*256+residual)/549);self.assertGreaterEqual(which[position+n],K);cases+=1
  self.assertGreater(cases,2000000)
 def test_only_duration_diff_and_original_provenance(self):
  plans,cert,kw=fixture([note(1,100,1)]);old=copy.deepcopy(plans);out,proof=compile_gates(plans,cert,**kw)
  self.assertEqual(plans,old);self.assertGreater(out['first']['notes'][0]['duration'],1);self.assertEqual(proof['provenance'][0]['original_duration'],1)
  with self.assertRaisesRegex(ValueError,'already lowered'):compile_gates(out,cert,**kw)
 def test_samekey_cluster_not_pernote(self):
  plans,cert,kw=fixture([note(1,100,1),note(2,110,1)]);out,p=compile_gates(plans,cert,**kw);a,b=out['first']['notes'];self.assertEqual(a['tick']+a['duration'],b['tick']+b['duration']);self.assertEqual(max(x['groups']for x in p['clusters']),2)
 def test_crossloop_first_and_periodic_steady_fixedpoint(self):
  ns=[note(1,110,1),note(2,990,1)];plans,cert,kw=fixture(ns,ns,end=1000,loop=100);cert[0]['decoded_frames']=280;cert[0]['pitch']=1024
  out,p=compile_gates(plans,cert,**kw);self.assertTrue(any(c['crosses_loop_seam']for c in p['clusters']));a,b=out['loop']['notes'];self.assertEqual(990+b['duration'],1010+a['duration'])
 def test_infinite_loop_cluster_refused(self):
  ns=[note(1,110,90),note(2,160,90)];plans,cert,kw=fixture(ns,ns,end=200,loop=100)
  with self.assertRaisesRegex(ValueError,'infinite'):compile_gates(plans,cert,**kw)
 def test_silent_and_other_notes_preserved(self):
  plans,cert,kw=fixture([note(1,100,1)]);plans['first']['silent_notes']=[note(2,120,4,key=61)]
  out,p=compile_gates(plans,cert,**kw);self.assertEqual(out['first']['silent_notes'],plans['first']['silent_notes']);plans['first']['silent_notes'][0]['key']=60
  with self.assertRaisesRegex(ValueError,'silent same-key'):compile_gates(plans,cert,**kw)
 def test_modulation_and_postgate_cc_refuse(self):
  plans,cert,kw=fixture([note(1,100,1)]);bad=copy.deepcopy(cert);bad[0]['hardware_pitch_lfo_depth']=1
  with self.assertRaisesRegex(ValueError,'modulation'):compile_gates(plans,bad,**kw)
  plans['first']['controls_and_flow']=[dict(event_order=2,tick=102,channel=0,type='controller',controller=7,value=100)]
  with self.assertRaisesRegex(ValueError,'controller collision'):compile_gates(plans,cert,**kw)
 def test_multilayer_group_uses_common_deadline(self):
  plans,cert,kw=fixture([note(1,100,1,layer=0,count=2),note(1,100,1,region=1,layer=1,count=2)]);plans['first']['regions'].append(copy.deepcopy(plans['first']['regions'][0]));cert[1]=copy.deepcopy(cert[0]);cert[1]['decoded_frames']=112
  out,p=compile_gates(plans,cert,**kw);self.assertEqual(out['first']['notes'][0]['duration'],out['first']['notes'][1]['duration'])
  del cert[1]
  with self.assertRaisesRegex(ValueError,'mixed eligible'):compile_gates(plans,cert,**kw)
 def test_zero_initial_countdown_and_exact_divisibility(self):
  # N=1, increment256: duration1 would start at remaining0 and expire on
  # the next source call; require duration2 for the declared full batch gap.
  b=sample_bound(1,4096,256,TargetContract(1,0,0,1,1))
  self.assertEqual(b['minimum_gate_update_count'],1)
  self.assertEqual(b['duration_ticks'],2)
 def test_note_must_match_fixed_pitch_certificate(self):
  plans,cert,kw=fixture([note(1,100,1,key=61)])
  with self.assertRaisesRegex(ValueError,'certificate'):compile_gates(plans,cert,**kw)
  plans,cert,kw=fixture([note(1,100,0)])
  with self.assertRaisesRegex(ValueError,'original gate'):compile_gates(plans,cert,**kw)
 def test_declared_contract_validation(self):
  for c in [TargetContract(0,0),TargetContract(735,-1),TargetContract(True,0)]:
   with self.assertRaises(ValueError):sample_bound(56,1024,549,c)

if __name__=='__main__':unittest.main()
