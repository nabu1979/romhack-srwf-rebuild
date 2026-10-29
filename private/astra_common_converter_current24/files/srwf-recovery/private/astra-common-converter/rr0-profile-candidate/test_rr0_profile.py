import copy,unittest
import example
from rr0_profile_candidate import build_candidate_profile,verify_candidate_bundle,FORCE_STOP_FASTEST_LINEAR_SHIFT0
from ss_native_timing_fit import native_timing_plan

class ProfileGuardTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.args,cls.bundle=example.build()
 def test_explicit_parent_contract_and_words(self):
  b=type(self).bundle;c=b['certificate'];self.assertTrue(verify_candidate_bundle(b))
  self.assertEqual(c['target_contract']['target_callback_min_samples'],735);self.assertEqual(c['target_contract']['kon_to_koff_delay_max_samples'],1470);self.assertEqual(c['target_contract']['extra_callback_margin'],0)
  self.assertEqual((c['adsr1'],c['adsr2']),(0x0cff,0x5fc0));self.assertFalse(c['physical_timing_accepted']);self.assertFalse(c['audio_accepted']);self.assertEqual(c['force_release_host_model_samples'],2)
 def test_exact_mode_and_other_record_refused_before_builder(self):
  for key,value in [('candidate_mode','exact'),('record',0)]:
   args=copy.deepcopy(type(self).args);args[key]=value
   def forbidden(*a,**k):self.fail('builder must not be called')
   with self.assertRaises(ValueError):build_candidate_profile(forbidden,**args)
 def test_no_default_force_policy_and_unknown_policy_refused(self):
  args=copy.deepcopy(type(self).args);del args['force_release_policy']
  with self.assertRaises(TypeError):build_candidate_profile(example.cp.profile,**args)
  args['force_release_policy']='source-rr0-finite-fit'
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
 def test_no_keyfit_only_or_original_gate_admission(self):
  args=copy.deepcopy(type(self).args);args['lowering_certificate']=None
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
  args=copy.deepcopy(type(self).args);args['lowered_plans']=args['original_plans']
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
 def test_mutated_compiler_certificate_and_gate_refused(self):
  args=copy.deepcopy(type(self).args);args['lowering_certificate']['contract']['kon_to_koff_delay_max_samples']+=1
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
  args=copy.deepcopy(type(self).args);n=next(n for n in args['lowered_plans']['first']['notes']if n['region_id']==0);n['duration']-=1
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
 def test_actual_terminal_payload_corruption_refused(self):
  args=copy.deepcopy(type(self).args);s=args['samples'][0];d=bytearray(args['adpcm']);d[s['bank_offset']+s['adpcm_size']-15]^=2;args['adpcm']=bytes(d)
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
 def test_source_tone_and_fixed_pitch_refused(self):
  args=copy.deepcopy(type(self).args);args['tone']=bytes([args['tone'][0]^1])+args['tone'][1:]
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
  args=copy.deepcopy(type(self).args);args['pitches'][0,36]=2049
  with self.assertRaises(ValueError):build_candidate_profile(example.cp.profile,**args)
 def test_stale_profile_stream_plan_and_contract_rejected(self):
  for mode in ('profile','streams','plan','contract'):
   b=copy.deepcopy(type(self).bundle)
   if mode=='profile':b['profile']['keyfits'][0]['fit']['adsr2']^=1
   elif mode=='streams':b['streams']['first']=b['streams']['first'][:-1]+bytes([b['streams']['first'][-1]^1])
   elif mode=='plan':b['lowered_plans']['first']['notes'][0]['duration']+=1
   else:b['certificate']['target_contract']['kon_to_koff_delay_max_samples']+=1
   with self.assertRaises(ValueError):verify_candidate_bundle(b)
 def test_missing_certified_key_consumption_refused(self):
  def missing(*args,**kwargs):return dict(c='',keyfits=[])
  with self.assertRaisesRegex(ValueError,'consume each'):build_candidate_profile(missing,**copy.deepcopy(type(self).args))
 def test_non_rr0_fallback_exact_and_legacy_rr0_still_refuses(self):
  args=type(self).args;b=type(self).bundle;count=0
  for k in b['profile']['keyfits']:
   r=args['lowered_plans']['first']['regions'][k['region']];env=example.cp.decode_layer(args['tone'][r['region_offset']:r['region_offset']+32])['envelope']
   if env['release']==0:
    with self.assertRaisesRegex(ValueError,'infinite attack/release unsupported'):native_timing_plan(env,k['source_pitch'])
   else:
    targets,fit=args['envelope_fallback'](env,k['source_pitch']);self.assertEqual(k['targets'],targets);self.assertEqual(k['fit'],fit);count+=1
  self.assertEqual(count,158)

if __name__=='__main__':unittest.main()
