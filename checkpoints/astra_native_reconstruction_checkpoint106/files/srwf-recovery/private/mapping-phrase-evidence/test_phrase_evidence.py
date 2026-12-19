import copy
import json
import unittest
from pathlib import Path
import phrase_evidence as p


def record(index, keys, ticks=None, channel=2, ppqn=480):
    if ticks is None:
        ticks = [i * 120 for i in range(len(keys))]
    ns = [{'key': k, 'tick': t, 'channel': channel, 'event_index': i * 3,
           'note_index': i, 'program': 4} for i, (k, t) in enumerate(zip(keys, ticks))]
    r = p.prepare_record(index, ns, ppqn, ticks[-1] + 120 if ticks else 0)
    r['payload_sha256'] = str(index)
    return r

# Nonrepeating distinctive phrase: test data only, not from the game.
KEYS = [60, 64, 62, 67, 65, 71, 69, 62, 66, 61, 68, 63, 70, 65, 72, 67, 61, 69, 64, 73]
TICKS = [0, 120, 360, 480, 600, 960, 1080, 1200, 1440, 1500, 1680, 1920, 2040, 2280, 2400, 2640, 2700, 2940, 3060, 3300]


class Synthetic(unittest.TestCase):
    def test_transposition_tempo_and_channel_reassignment(self):
        ps = {7: record(7, [k+5 for k in KEYS], [t*2+960 for t in TICKS], 14)}
        ss = {42: record(42, KEYS, TICKS, 3)}
        m = p.find_matches(ps, ss)[7,42]
        self.assertEqual(max(x['length'] for x in m), len(KEYS))
        self.assertAlmostEqual(m[0]['scale'], 2)
        self.assertEqual(m[0]['transposition'], 5)
        self.assertEqual(m[0]['ps_channel'],14)
        self.assertEqual(m[0]['ss_channel'],3)

    def test_no_ordinal_prior(self):
        ps = {7: record(7, KEYS, TICKS)}
        ss = {7: record(7, list(reversed(KEYS)), TICKS), 42: record(42, KEYS, TICKS)}
        m = p.find_matches(ps,ss)
        self.assertIn((7,42),m)
        self.assertNotIn((7,7),m)

    def test_octave_variant_is_not_strict(self):
        altered = [k + (12 if i % 2 else 0) for i,k in enumerate(KEYS)]
        ps = {0: record(0, altered, TICKS)}; ss = {3: record(3, KEYS, TICKS)}
        self.assertFalse(p.find_matches(ps,ss))
        self.assertTrue(p.find_matches(ps,ss,True))

    def test_rhythm_conflict_rejected(self):
        a = record(0,KEYS,TICKS)['notes']
        # Monotonic but non-affine rhythm conflicts with exactly matching pitches.
        wrong = [i * 150 + (100 if i%2 else 0) for i in range(len(KEYS))]
        b = record(1,KEYS,wrong)['notes']
        self.assertIsNone(p.fit_rhythm(a,b))
        self.assertFalse(p.find_matches({0:record(0,KEYS,TICKS)},{1:record(1,KEYS,wrong)}))

    def test_simultaneous_vs_successive_rejected(self):
        a = record(0,KEYS,TICKS)['notes']; b = copy.deepcopy(a)
        b[1]['tick'] = b[0]['tick']
        self.assertIsNone(p.fit_rhythm(a,b))

    def test_exact_rhythm_uses_integer_proof(self):
        a = record(0,KEYS,[2*t+10 for t in TICKS])['notes']
        b = record(1,KEYS,TICKS)['notes']
        self.assertTrue(p.exact_affine_onsets(a,b))
        a[5]['tick'] += 1
        self.assertFalse(p.exact_affine_onsets(a,b))
        self.assertIsNotNone(p.fit_rhythm(a,b))

    def test_small_jitter_accepted(self):
        a = record(0,KEYS,TICKS)['notes']
        b = record(1,KEYS,[t+(8 if i%2 else 0) for i,t in enumerate(TICKS)])['notes']
        self.assertIsNotNone(p.fit_rhythm(a,b))

    def test_low_diversity_repeated_accompaniment_not_seeded(self):
        a = record(0,[60,67]*50)
        self.assertFalse(p.seed_index({0:a}))

    def test_short_input_not_fabricated(self):
        self.assertFalse(p.find_matches({0:record(0,KEYS[:7])},{1:record(1,KEYS)}))

    def test_ppqn_normalization(self):
        a = record(0,KEYS,[2*t for t in TICKS],ppqn=960)['notes']
        b = record(1,KEYS,TICKS,ppqn=480)['notes']
        self.assertAlmostEqual(p.fit_rhythm(a,b,960,480)['scale'],1)

    def test_no_note_double_count(self):
        m = {'length':20,'ps_channel':2,'ss_channel':5,'ps_start':0,'ss_start':0,'max_error_beats':0}
        n = dict(m,length=12,ps_start=5,ss_start=100)
        self.assertEqual(p.select_nonoverlapping([m,n]),[m])
        n = dict(m,length=12,ps_start=100,ss_start=5)
        self.assertEqual(p.select_nonoverlapping([m,n]),[m])

    def test_disjoint_time_placement_not_coherent(self):
        r = record(0,KEYS*3)
        base = {'length':12,'ps_channel':2,'ss_channel':2,'ps_start':0,'ss_start':0,
                'max_error_beats':0,'scale':1,'offset_beats':0}
        conflicting = dict(base,ps_start=20,ss_start=20,offset_beats=10)
        self.assertEqual(len(p.coherent_matches([base,conflicting],r)),1)

    def test_duplicate_payload_tie_preserved(self):
        ps={0:record(0,KEYS,TICKS)}; ss={33:record(33,KEYS,TICKS),60:record(60,KEYS,TICKS)}
        ss[60]['payload_sha256']=ss[33]['payload_sha256']
        matches=p.find_matches(ps,ss)
        pairs={key:p.summarize_pair(*key,value,ps,ss) for key,value in matches.items()}
        row=p.rank_rows(pairs,ps,ss)[0]
        self.assertEqual(row['best_indices'],[33,60])
        self.assertEqual(row['label'],'identical_payload_registration_tie')
        self.assertFalse(row['mapping_adopted'])

    def test_source_locator_detects_changes(self):
        r=record(0,KEYS,TICKS)
        before=p.source_locator(r,2,0,12)
        r['notes'][4]['key'] += 1
        after=p.source_locator(r,2,0,12)
        self.assertNotEqual(before['source_note_locator_sha256'],after['source_note_locator_sha256'])

    def test_nonmonotonic_source_rejected(self):
        with self.assertRaises(ValueError): record(0,KEYS,list(reversed(TICKS)))


class OriginalIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ps,cls.ss,cls.provenance = p.load_catalogs(p.INVENTORY/'inputs/ps-f/files/BGM.BIN',p.HERE.parent/'ss-recovered/inputs/ss-f/files/BGM.BIN')
        cls.report = json.loads((p.HERE/'reports/PHRASE_EVIDENCE.json').read_text())

    def test_original_inventory_and_short_sequences(self):
        self.assertEqual((len(self.ps),len(self.ss)),(60,65))
        self.assertEqual((len(self.ps[67]['notes']),len(self.ps[68]['notes'])),(7,20))
        self.assertEqual(self.ss[33]['payload_sha256'],self.ss[60]['payload_sha256'])

    def test_every_report_witness_reaudits_original(self):
        self.assertEqual(p.audit_report(self.report,self.ps,self.ss),self.report['audit_verified_witnesses'])

    def test_bad_witness_is_rejected(self):
        report=copy.deepcopy(self.report)
        pair=next(r['candidates'][0] for r in report['analyses']['strict_semitone']['ps_rows'] if r['candidates'])
        pair['witnesses'][0]['ps']['first_event_index'] += 1
        with self.assertRaises(ValueError):p.audit_report(report,self.ps,self.ss)

    def test_no_ordinal_or_mio_adoption(self):
        for mode in self.report['analyses'].values():
            self.assertEqual(mode['ss31_mio_long_phrase_candidates'],[])
            for row in mode['ps_rows']:self.assertFalse(row['mapping_adopted'])
        rows={r['ps_index']:r for r in self.report['analyses']['strict_semitone']['ps_rows']}
        self.assertEqual(rows[28]['best_indices'],[32])
        self.assertEqual(rows[31]['best_indices'],[35])
        self.assertEqual(rows[29]['best_indices'],[33,60])

    def test_long_primary_witness_not_short_gram(self):
        rows={r['ps_index']:r for r in self.report['analyses']['strict_semitone']['ps_rows']}
        self.assertEqual(rows[6]['candidates'][0]['longest_coherent_run_notes'],376)
        self.assertGreaterEqual(rows[6]['candidates'][0]['ps_coverage']['time_union_fraction'],.9)

    def test_reverse_index_preserves_all_65_registrations(self):
        for mode in self.report['analyses'].values():
            rows = mode['ss_registration_index']
            self.assertEqual([r['ss_index'] for r in rows],list(range(65)))
            self.assertEqual(rows[31]['all_nonzero_ps_candidate_metrics'],[])
            self.assertTrue(rows[33]['all_nonzero_ps_candidate_metrics'])
            self.assertTrue(rows[60]['all_nonzero_ps_candidate_metrics'])

    def test_reports_contain_no_score_arrays(self):
        forbidden={'events','key','velocity','duration','note_data','raw_bytes','audio'}
        def visit(obj):
            if isinstance(obj,dict):
                self.assertFalse(forbidden & obj.keys())
                for v in obj.values():visit(v)
            elif isinstance(obj,list):
                for v in obj:visit(v)
        visit(self.report)


if __name__=='__main__':unittest.main(verbosity=2)
