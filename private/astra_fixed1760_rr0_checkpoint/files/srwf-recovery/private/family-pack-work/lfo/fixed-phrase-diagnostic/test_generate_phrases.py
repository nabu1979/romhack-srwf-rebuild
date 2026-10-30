"""Input-driven bounded generator tests; all source-derived outputs stay private."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
import numpy as np
from scipy.signal import resample_poly
import generate_phrases as g
from spu_adpcm import encode_oneshot,decode_playback,decode_block

class PhraseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source,cls.driver,cls.region,cls.cfg,cls.pcm8,cls.plan,cls.bank=g.authenticate()
        cls.output=g.P/'generated-final'
        cls.manifest=json.loads((cls.output/'manifest.json').read_text())
        cls.kernel=g.filter_kernel()

    def test_authenticated_source_and_loop_routes(self):
        self.assertEqual([r['gate_frames_nominal']for r in self.plan['routes']],[195560,100000,107986])
        self.assertEqual([r['half_rate_frames']for r in self.plan['routes']],[130517,82737,86730])
        self.assertEqual([r['proposed_adpcm_bytes']for r in self.plan['routes']],[74608,47296,49584])
        self.assertEqual([r['derived_native_program']for r in self.plan['routes']],[17,18,19])
        self.assertEqual(len(self.bank),95088)
        for r in self.plan['routes']:
            self.assertNotEqual(r['wire']['first']['index'],r['wire']['loop']['index'])
            self.assertEqual(r['source_release_bound_frames'],65474)

    def test_trajectory_has_post_gate_bends(self):
        for route,expected in zip(self.plan['routes'],([107,110,114],[10,8,6,4,2,0],[])):
            pitches,meta=g.trajectory(self.source,self.driver,self.region,route)
            self.assertEqual([e['bend']for e in meta['post_gate_events']],expected)
            self.assertEqual(len(pitches),route['gate_frames_nominal']+65474)
            self.assertTrue(meta['first_and_steady_context_identical'])
            self.assertEqual(meta['all_source_base_pitch_EG_scales'],[0])

    def test_source_oracle_all_actual_frames(self):
        self.assertEqual(sum(x['source_oracle']['frames']for x in self.manifest['phrases']),599968)
        for row in self.manifest['phrases']:
            self.assertEqual(row['source_oracle']['mismatches'],0)
            pcm=(self.output/('phrase-'+row['name']+'-source-44100.pcm16le')).read_bytes()
            self.assertEqual(g.sha(pcm),row['source_oracle']['raw_waveform_sha256'])
            trace=self.output/'oracle-private'/(row['name']+'-oracle-private.trace')
            self.assertEqual(g.sha(trace.read_bytes()),row['source_oracle']['trace_sha256'])

    def test_first_raw_sample_fetch_is_not_gain_scaled(self):
        pitches,_=g.trajectory(self.source,self.driver,self.region,self.plan['routes'][0])
        raw,trace=g.render_raw(self.pcm8,self.region,self.cfg,pitches[:512])
        sample=struct.unpack_from('b',self.pcm8)[0]*256
        self.assertEqual(int(raw[0]),sample)
        saved=np.fromfile(self.output/'phrase-A-source-44100.pcm16le',dtype='<i2')
        np.testing.assert_array_equal(raw,saved[:512])
        # The chosen full-tail carrier keeps nonzero samples; no source release
        # envelope/gain was silently applied to the waveform a second time.
        self.assertGreater(np.max(abs(saved[-1024:].astype(np.int32))),1000)

    def test_explicit_phase_changes_waveform(self):
        pitches,_=g.trajectory(self.source,self.driver,self.region,self.plan['routes'][0])
        a,_=g.render_raw(self.pcm8,self.region,self.cfg,pitches[:1024],counter=0,timer=1)
        b,_=g.render_raw(self.pcm8,self.region,self.cfg,pitches[:1024],counter=128,timer=1)
        self.assertTrue(np.any(a!=b))

    def test_oracle_compiled_for_alternative_explicit_phase(self):
        pitches,_=g.trajectory(self.source,self.driver,self.region,self.plan['routes'][0]);pitches=pitches[:8192]
        raw,trace=g.render_raw(self.pcm8,self.region,self.cfg,pitches,counter=63,timer=7)
        with tempfile.TemporaryDirectory(prefix='fixed3-private-phase-') as td:
            meta=g.source_oracle.compare(self.output/'oracle-private/scsp-oracle-private',Path(td),'phase',self.pcm8,pitches,self.region['loop_start_frames'],self.region['pcm_frames'],63,7,trace)
            self.assertEqual(meta['mismatches'],0)

    def test_antialias_kernel_contract(self):
        desc=g.filter_description(self.kernel)
        self.assertEqual(desc['taps'],257);self.assertEqual(desc['cutoff_hz'],9500)
        self.assertLess(desc['max_stopband_amplitude_at_and_above_11025Hz'],1e-4)
        self.assertLess(desc['passband_0_to_8000Hz_max_amplitude_error'],1e-3)
        np.testing.assert_allclose(self.kernel,self.kernel[::-1],atol=1e-16)
        self.assertAlmostEqual(float(sum(self.kernel)),1.0,places=13)

    def test_filter_rejects_alias_not_merely_decimates(self):
        t=np.arange(44100,dtype=float)
        high=10000*np.sin(2*np.pi*15000*t/44100)
        filtered=resample_poly(high,1,2,window=self.kernel,padtype='constant')[256:-256]
        unfiltered=high[::2][256:-256]
        self.assertLess(np.sqrt(np.mean(filtered**2))/np.sqrt(np.mean(unfiltered**2)),1e-4)
        low=10000*np.sin(2*np.pi*1000*t/44100)
        low_filtered=resample_poly(low,1,2,window=self.kernel,padtype='constant')[256:-256]
        self.assertLess(abs(np.sqrt(np.mean(low_filtered**2))/np.sqrt(np.mean(low[::2][256:-256]**2))-1),1e-3)

    def test_filter_alignment_and_lengths(self):
        impulse=np.zeros(2048,dtype=np.int16);impulse[1024]=10000
        result=g.downsample(impulse,self.kernel)
        self.assertEqual(len(result),1024);self.assertEqual(int(np.argmax(result)),512)
        self.assertEqual(len(g.downsample(np.arange(103,dtype=np.int16),self.kernel)),52)

    def test_no_overflow_normalization_or_clamp(self):
        for values in ([32768.0],[-32769.0],[float('nan')],[float('inf')]):
            with self.assertRaises(ValueError):g.quantize_no_clamp(values)
        self.assertEqual(g.quantize_no_clamp([1.4,-1.4]).tolist(),[1,-1])
        with self.assertRaises(ValueError):g.downsample([],self.kernel)
        with self.assertRaises(ValueError):g.downsample(np.zeros(g.MAX_SOURCE_FRAMES+1),self.kernel)

    def test_trajectory_bounds_and_side_effect_reject(self):
        route=copy.deepcopy(self.plan['routes'][0]);route['gate_frames_nominal']=g.MAX_SOURCE_FRAMES
        with self.assertRaises(ValueError):g.trajectory(self.source,self.driver,self.region,route)
        route=copy.deepcopy(self.plan['routes'][0]);route['control_context']['relative_controls'][0]['type']='program'
        with self.assertRaises(ValueError):g.trajectory(self.source,self.driver,self.region,route)
        pitches,_=g.trajectory(self.source,self.driver,self.region,self.plan['routes'][0])
        for c,t in ((256,1),(0,0),(-1,1),(0,65536)):
            with self.assertRaises(ValueError):g.render_raw(self.pcm8,self.region,self.cfg,pitches[:4],counter=c,timer=t)
        with self.assertRaises(ValueError):g.render_raw(self.pcm8[:-1],self.region,self.cfg,pitches[:4])

    def test_source_control_event_applies_at_documented_frame(self):
        route=self.plan['routes'][0];pitches,meta=g.trajectory(self.source,self.driver,self.region,route)
        for event in meta['events'][1:]:
            self.assertEqual(int(pitches[event['frame']]),event['source_pitch_register'])
        self.assertEqual(meta['post_gate_events'][0]['relative_tick'],6571)

    def test_adpcm_headers_termination_and_decoder(self):
        for row in self.manifest['phrases']:
            data=(self.output/('phrase-'+row['name']+'.adpcm')).read_bytes()
            self.assertEqual(len(data),row['adpcm_bytes']);self.assertEqual(data[0]>>4,0)
            self.assertEqual(data[-16:],bytes([0,1])+bytes(14))
            self.assertTrue(all(data[i+1]==0 for i in range(0,len(data)-16,16)))
            decoded=decode_playback(data,row['encoding']['padded_frames']+56)
            self.assertEqual(decoded[row['encoding']['padded_frames']:],[0]*56)
            saved=np.fromfile(self.output/('phrase-'+row['name']+'-decoded-22050.pcm16le'),dtype='<i2')
            self.assertEqual(decoded,saved.tolist())

    def test_codec_synthetic_exact_zero_and_budget(self):
        data,meta=encode_oneshot([0]*29,48)
        self.assertEqual(len(data),48);self.assertEqual(decode_playback(data,112),[0]*112)
        with self.assertRaises(ValueError):encode_oneshot([0]*29,47)
        with self.assertRaises(ValueError):decode_block(bytes([0xf0,0])+bytes(14))

    def test_full_tail_lengths_and_native_pitch(self):
        self.assertEqual(self.manifest['native_pitch'],2048)
        self.assertEqual(self.manifest['appended_adpcm_bytes'],171488)
        self.assertEqual(self.manifest['total_with_old_bank_bytes'],266576)
        self.assertEqual([r['source_frames']for r in self.manifest['phrases']],[261034,165474,173460])
        for row in self.manifest['phrases']:
            self.assertEqual(row['encoding']['original_frames'],row['stored_frames'])
            self.assertGreaterEqual(row['encoding']['padded_frames']*2,row['source_frames'])

    def test_gaussian_source_identity_and_phase_contract(self):
        decoded=np.fromfile(self.output/'phrase-A-decoded-22050.pcm16le',dtype='<i2')
        waveform,meta=g.gaussian_reconstruct(decoded,8192)
        saved=np.fromfile(self.output/'phrase-A-gaussian-44100.pcm16le',dtype='<i2')
        np.testing.assert_array_equal(waveform,saved[:8192]);self.assertTrue(np.all(waveform[:4]==0))
        self.assertEqual(meta['pitch'],2048);self.assertEqual(meta['source_key_on_silent_frames'],4)
        with self.assertRaises(ValueError):g.gaussian_reconstruct(decoded,16,pitch=4096)
        with self.assertRaises(ValueError):g.gaussian_reconstruct([0]*4,128)

    def test_actual_generated_artifact_hashes(self):
        for row in self.manifest['phrases']:
            for name,meta in row['files'].items():
                blob=(self.output/name).read_bytes();self.assertEqual(len(blob),meta['bytes']);self.assertEqual(g.sha(blob),meta['sha256'])
        body={k:v for k,v in self.manifest.items()if k!='identity_sha256'}
        self.assertEqual(g.sha(g.canonical(body)),self.manifest['identity_sha256'])

    def test_final_dependency_provenance(self):
        for name,digest in self.manifest['dependencies_sha256'].items():
            self.assertEqual(g.sha((g.ROOT/name).read_bytes()),digest)
        self.assertEqual(self.manifest['retained_old_bank']['sha256'],g.OLD_BANK_SHA)

    def test_fresh_private_output_only(self):
        with self.assertRaises(ValueError):g.generate(self.output)
        with self.assertRaises(ValueError):g.generate(Path('/tmp/forbidden-fixed3-output'))

if __name__=='__main__':unittest.main(verbosity=2)
