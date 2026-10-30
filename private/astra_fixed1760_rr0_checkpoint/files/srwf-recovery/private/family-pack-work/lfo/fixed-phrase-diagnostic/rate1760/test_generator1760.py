"""Private exact-decoder/rational1760 generator verification."""
from pathlib import Path
import copy
import json
import math
import tempfile
import unittest
import wave
import numpy as np
from scipy.signal import resample_poly
import generate1760 as g
import pinned_spu1760 as s

class Generator1760Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.frozen,cls.plan,cls.raws,cls.bank=g.authenticated_inputs();cls.h=g.kernel()
  cls.output=g.P/'generated-final';cls.m=json.loads((cls.output/'manifest.json').read_text())
  cls.exe=cls.output/'spu-oracle-private/spu-decode-release-private'
 def test_frozen_inputs_and_full_source_tail(self):
  self.assertEqual(g.sha((g.FROZEN/'manifest.json').read_bytes()),g.FROZEN_MANIFEST_SHA)
  self.assertEqual([len(x)for x in self.raws],[261034,165474,173460])
  self.assertEqual(self.m['source_raw_frames_reused'],599968)
  self.assertTrue(self.m['source_oracle_reused_without_regeneration'])
  self.assertEqual(self.m['frozen2048_before_after_sha256'],g.snapshot_frozen())
 def test_exact_rate_not_representation_ratio(self):
  self.assertEqual(g.RATIO.numerator,55);self.assertEqual(g.RATIO.denominator,128)
  self.assertEqual(float(g.STORED_RATE),18949.21875)
  self.assertEqual(self.m['native_pitch'],1760)
  self.assertNotEqual(g.RATIO,g.Fraction(110,181))
 def test_exact_lengths_and_bank(self):
  self.assertEqual([x['stored_frames']for x in self.m['phrases']],[112164,71103,74534])
  self.assertEqual([x['adpcm_bytes']for x in self.m['phrases']],[64112,40656,42608])
  self.assertEqual(self.m['total_with_old_bank_bytes'],242464)
  self.assertEqual(len(self.bank),95088)
  for raw,route in zip(self.raws,self.plan['routes']):
   self.assertEqual(route['stored_frames'],math.ceil(len(raw)*g.RATIO))
 def test_antialias_response_below_nyquist(self):
  meta=g.filter_metadata(self.h)
  self.assertLess(meta['stopband_start_hz'],meta['stored_nyquist_hz'])
  self.assertLess(meta['max_stopband_amplitude'],1e-4)
  self.assertLess(meta['max_passband_amplitude_error'],1e-3)
  self.assertAlmostEqual(sum(self.h),1,places=12)
  np.testing.assert_allclose(self.h,self.h[::-1],atol=1e-16)
 def test_rational_group_delay_and_alignment(self):
  meta=g.filter_metadata(self.h)
  self.assertEqual(meta['group_delay_upsampled_ticks'],7040)
  self.assertEqual(meta['group_delay_source_frames'],[128,1])
  self.assertEqual(meta['group_delay_stored_frames'],[55,1])
  self.assertEqual(meta['scipy_prepad_upsampled_ticks'],128)
  self.assertEqual(meta['scipy_removed_stored_frames'],56)
  impulse=np.zeros(2560,dtype=np.int16);impulse[1280]=10000
  y=g.resample_raw(impulse,self.h)
  self.assertEqual(int(np.argmax(y)),550)
 def test_alias_suppression_and_passband(self):
  t=np.arange(44100,dtype=float)
  high=12000*np.sin(2*np.pi*14000*t/44100)
  got=resample_poly(high,55,128,window=self.h,padtype='constant')[256:-256]
  self.assertLess(math.sqrt(float(np.mean(got**2)))/12000,1e-4)
  low=12000*np.sin(2*np.pi*1000*t/44100)
  got=resample_poly(low,55,128,window=self.h,padtype='constant')[256:-256]
  self.assertLess(abs(math.sqrt(float(np.mean(got**2)))/(12000/math.sqrt(2))-1),1e-3)
 def test_resample_length_boundaries(self):
  for n in (1,2,54,55,127,128,129,255,256,257,1025):
   y=g.resample_raw(np.zeros(n,dtype=np.int16),self.h)
   self.assertEqual(len(y),math.ceil(n*g.RATIO))
  with self.assertRaises(ValueError):g.resample_raw([],self.h)
  with self.assertRaises(ValueError):g.resample_raw(np.zeros(g.old.MAX_SOURCE_FRAMES+1),self.h)
 def test_no_implicit_clamp_or_normalization(self):
  for x in ([32768],[-32769],[float('nan')],[float('inf')]):
   with self.assertRaises(ValueError):g.old.quantize_no_clamp(x)
 def test_predictors_are_separately_shifted(self):
  block=bytes([0x1c,0])+bytes(14)
  exact,_=s.decode_block(block,(1,0));model,_=g.old.decode_block(block,(1,0))
  self.assertEqual(exact[0],0);self.assertEqual(model[0],1)
  self.assertNotEqual(exact,model)
 def test_decode_reserved_shift_and_filter_boundaries_against_source(self):
  blocks=[]
  for f in range(16):
   for shift in range(16):
    blocks.append(bytes([f*16+shift,0])+bytes(((f*17+shift*31+i*73)&255)for i in range(14)))
  data=b''.join(blocks)
  for history in ((0,0),(32767,-32768),(-32768,32767)):
   expected=[];h=history
   for block in blocks:
    values,h=s.decode_block(block,h);expected.extend(values)
   with tempfile.TemporaryDirectory(prefix='private1760-decoder-boundary-')as td:
    meta=s.compare_decoder(self.exe,Path(td),'allheaders',data,expected,history)
    self.assertEqual(meta['mismatches'],0)
    self.assertEqual(meta['frames'],256*28)
    # Reset predictor history for EACH header as well, so the three extreme
    # histories are genuinely crossed with every filter/reserved shift.
    for block in blocks:
     values,_=s.decode_block(block,history)
     one=s.compare_decoder(self.exe,Path(td),'reset-each-header',block,values,history)
     self.assertEqual(one['frames'],28);self.assertEqual(one['mismatches'],0)
 def test_decoder_domain_rejection(self):
  with self.assertRaises(ValueError):s.decode_block(bytes(15))
  with self.assertRaises(ValueError):s.decode_block(bytes(16),(32768,0))
  with self.assertRaises(ValueError):s.decode_block(bytes(16),(True,0))
  with self.assertRaises(ValueError):s.decode_oneshot(bytes(16),28)
 def test_every_generated_target_block_matches_pinned_decode(self):
  for row in self.m['phrases']:
   self.assertEqual(row['target_decoder_differential']['mismatches'],0)
   name='phrase-'+row['name'];data=(self.output/(name+'.adpcm')).read_bytes()
   decoded=s.decode_oneshot(data,len(data)//16*28)
   saved=np.fromfile(self.output/(name+'-pinned-decoded-rate1760.pcm16le'),dtype='<i2')
   self.assertEqual(decoded,saved.tolist())
   self.assertGreater(row['encoder_model_vs_pinned_decoder']['maximum_absolute_error'],0)
 def test_terminal_no_repeat_and_silence(self):
  for row in self.m['phrases']:
   data=(self.output/('phrase-'+row['name']+'.adpcm')).read_bytes()
   self.assertEqual(data[-16:],bytes([0,1])+bytes(14))
   self.assertTrue(all(data[i+1]==0 for i in range(0,len(data)-16,16)))
   decoded=s.decode_oneshot(data,row['encoding']['padded_frames']+56)
   self.assertEqual(decoded[row['encoding']['padded_frames']:],[0]*56)
   altered=bytearray(data);altered[1]=3
   with self.assertRaises(ValueError):s.decode_oneshot(bytes(altered),len(decoded))
 def test_full_native_release_timing_verified_not_shortened(self):
  self.assertEqual(self.m['pinned_target_oracle']['native_release'],dict(release_ticks=22264,final_level=0))
  for row in self.m['phrases']:
   timing=row['native_tail_timing']
   self.assertEqual(timing['source_minus_native_release_nominal_frames'],43210)
   self.assertGreaterEqual(timing['padded_data_surplus_after_gate_plus_native_release_frames'],43210)
   self.assertEqual(row['source_frames']-row['route']['gate_frames_nominal'],65474)
 def test_gaussian_uses_actual1760_phase_accumulation(self):
  row=self.m['phrases'][0];data=(self.output/'phrase-A.adpcm').read_bytes();decoded=s.decode_oneshot(data,len(data)//16*28)
  values,meta=s.gaussian(decoded,8192,1760)
  saved=np.fromfile(self.output/'phrase-A-gaussian-44100.pcm16le',dtype='<i2')
  np.testing.assert_array_equal(values,saved[:8192])
  self.assertEqual(meta['fractional_phase_period_frames'],128)
  self.assertTrue(np.all(values[:4]==0))
  other,_=s.gaussian(decoded,8192,2048);self.assertTrue(np.any(values!=other))
  with self.assertRaises(ValueError):s.gaussian(decoded,4,0)
  with self.assertRaises(ValueError):s.gaussian([0]*4,100,1760)
 def test_no_rounded_stored_rate_wav(self):
  for path in self.output.glob('*.wav'):
   with wave.open(str(path),'rb')as w:self.assertEqual(w.getframerate(),44100)
  self.assertFalse(any('18949' in x.name for x in self.output.glob('*.wav')))
 def test_frozen2048_corrected_read_only_comparison(self):
  report=json.loads((self.output/'corrected-frozen2048/report.json').read_text())
  self.assertFalse(report['shared_codec_or_frozen_outputs_modified'])
  self.assertEqual(report['frozen_manifest_sha256'],g.FROZEN_MANIFEST_SHA)
  self.assertTrue(self.m['frozen2048_unchanged'])
  for row in report['phrases']:
   self.assertEqual(row['decoder_differential']['mismatches'],0)
   self.assertEqual(row['native_pitch'],2048)
   self.assertGreater(row['encoder_model_vs_exact_decoder']['maximum_absolute_error'],0)
 def test_artifact_and_dependency_hashes(self):
  for row in self.m['phrases']:
   for name,meta in row['files'].items():
    blob=(self.output/name).read_bytes();self.assertEqual(len(blob),meta['bytes']);self.assertEqual(g.sha(blob),meta['sha256'])
  for name,digest in self.m['dependencies_sha256'].items():self.assertEqual(g.sha((g.old.ROOT/name).read_bytes()),digest)
  self.assertEqual(g.sha(g.canonical({k:v for k,v in self.m.items()if k!='identity_sha256'})),self.m['identity_sha256'])
 def test_fresh_rate1760_output_only(self):
  with self.assertRaises(ValueError):g.generate(self.output)
  with self.assertRaises(ValueError):g.generate(g.BASE/'forbidden1760-output')

if __name__=='__main__':unittest.main(verbosity=2)
