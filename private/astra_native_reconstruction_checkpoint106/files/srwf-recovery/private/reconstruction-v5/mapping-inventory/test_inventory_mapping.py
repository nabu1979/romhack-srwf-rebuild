#!/usr/bin/env python3
"""Synthetic feature invariants and private original-catalog integration checks."""
import copy
import json
from pathlib import Path
import unittest
import inventory_mapping as subject


def notes(keys=(60, 62, 65, 63, 67, 71, 62, 60, 68), ticks=None, channel=0):
    ticks = ticks if ticks is not None else [i * 100 for i in range(len(keys))]
    return [{'key': key, 'tick': tick, 'channel': channel} for key, tick in zip(keys, ticks)]


class FeatureTests(unittest.TestCase):
    def test_transposition(self):
        original = notes()
        shifted = [{**n, 'key': n['key'] + 5} for n in original]
        for rhythm in (False, True):
            self.assertEqual(subject.features(original, normalized_rhythm=rhythm), subject.features(shifted, normalized_rhythm=rhythm))

    def test_uniform_time_scale_and_offset(self):
        original = notes(ticks=[0, 50, 150, 200, 400, 500, 550, 750, 850])
        scaled = [{**n, 'tick': n['tick'] * 3 + 12345} for n in original]
        self.assertEqual(subject.features(original, normalized_rhythm=True), subject.features(scaled, normalized_rhythm=True))

    def test_channel_renumbering(self):
        original = notes() + notes((71, 69, 67, 68, 65, 61), channel=3)
        renamed = [{**n, 'channel': (n['channel'] + 7) % 16} for n in original]
        for rhythm in (False, True):
            self.assertEqual(subject.features(original, normalized_rhythm=rhythm), subject.features(renamed, normalized_rhythm=rhythm))

    def test_no_cross_channel_fragments(self):
        original = notes((60, 62, 65), channel=0) + notes((60, 64, 67), channel=1)
        self.assertEqual(subject.features(original), set())

    def test_short_and_flat_do_not_match(self):
        self.assertEqual(subject.features(notes((60, 62, 65))), set())
        self.assertEqual(subject.features(notes((60,) * 20)), set())
        self.assertEqual(subject.rank_features(set(), {1: {(0, 2, 4)}, 7: set()})['best_indices'], [])

    def test_simultaneous_only_rhythm_empty(self):
        original = notes(ticks=[0] * 9)
        self.assertTrue(subject.features(original))
        self.assertEqual(subject.features(original, normalized_rhythm=True), set())

    def test_nonmonotonic_rhythm_rejected(self):
        original = notes(ticks=[0, 200, 100, 300, 400, 500, 600, 700, 800])
        with self.assertRaises(ValueError):
            subject.features(original, normalized_rhythm=True)

    def test_all_top_ties_preserved(self):
        query = subject.features(notes())
        ranked = subject.rank_features(query, {index: query for index in range(9)})
        self.assertEqual(ranked['best_indices'], list(range(9)))
        self.assertEqual(len(ranked['candidates']), 9)
        self.assertFalse(ranked['qualified_unique'])

    def test_catalog_numbering_has_no_matching_prior(self):
        query = subject.features(notes())
        catalog = {7: query, 42: set(), 4: {(0, 1, 2, 3, 4, 5)}}
        first = subject.rank_features(query, catalog)
        renamed = subject.rank_features(query, {100 - index: group for index, group in reversed(list(catalog.items()))})
        self.assertEqual(first['best_indices'], [7])
        self.assertEqual(renamed['best_indices'], [93])
        self.assertEqual(first['best_score'], renamed['best_score'])

    def test_empty_catalog(self):
        self.assertEqual(subject.rank_features(subject.features(notes()), {})['best_indices'], [])

    def test_classification_does_not_adopt_or_resolve_duplicate(self):
        metric = {'best_indices': [33, 60], 'qualified_unique': False, 'query_fragments': 50}
        self.assertEqual(subject.classify({'triage_threshold_pass': False}, metric, metric, [[33, 60]]), 'exact_payload_duplicate_ambiguity')


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = subject.make_report(subject.HERE / 'inputs/ps-f/files/BGM.BIN', subject.RECOVERY / 'private/ss-recovered/inputs/ss-f/files/BGM.BIN')

    def test_whole_catalog_and_nonadoption(self):
        c = self.report['counts']
        self.assertEqual((c['ps_intervals'], c['ps_empty'], c['ps_nonempty'], c['ss_registrations']), (80, 20, 60, 65))
        self.assertEqual(c['ps_note_ons'], 88571)
        self.assertEqual(c['legacy_threshold_pass'], 40)
        self.assertEqual(c['formal_mappings_adopted'], 0)
        self.assertEqual(c['ss_statuses'], {'validated_first_loop': 61, 'validated_end': 4})
        for row in self.report['ps_review_rows'] + self.report['ss_registrations']:
            self.assertFalse(row['mapping_adopted'])
            self.assertFalse(row['identity_verified'])
            self.assertIsNone(row['title'])

    def test_exact_payload_duplicate(self):
        for field in ('tone', 'sequence', 'payload'):
            self.assertEqual(self.report['exact_duplicate_groups'][field], [[33, 60]])
        row = next(r for r in self.report['ps_review_rows'] if r['ps_archive_index'] == 29)
        self.assertEqual(row['legacy']['best_indices'], [33, 60])
        self.assertEqual(row['evidence_label'], 'exact_payload_duplicate_ambiguity')

    def test_short_sequences_not_discarded(self):
        rows = {r['ps_archive_index']: r for r in self.report['ps_review_rows']}
        for index, count in ((67, 7), (68, 20)):
            self.assertEqual(rows[index]['note_on_count'], count)
            self.assertEqual(rows[index]['evidence_label'], 'insufficient_fragments')

    def test_stable_reconstruction_and_no_score_export(self):
        saved = json.loads((subject.HERE / 'reports/CORRESPONDENCE_INVENTORY.json').read_text())
        self.assertEqual(self.report, saved)
        def walk(value):
            if isinstance(value, dict):
                self.assertNotIn('notes', value)
                self.assertNotIn('events', value)
                for child in value.values(): walk(child)
            elif isinstance(value, list):
                for child in value: walk(child)
        walk(self.report)


if __name__ == '__main__':
    unittest.main(verbosity=2)
