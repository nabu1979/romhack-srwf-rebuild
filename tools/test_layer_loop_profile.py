import copy
import unittest
from layer_loop_profile import unify
from ss_layer_plan import plan_loop_carry
from test_ss_layer_plan import bank, region, note, seq


def fixture():
    b = bank([region(10, 0, 127)])
    b['instrument_count'] = 2
    b['instruments'].append(dict(program=1, pitchbend_range=2,
                                 regions=[region(42, 0, 127, 200)]))
    q = seq([note(1)], [dict(event_order=0, type='loop_start'),
                         dict(event_order=2, type='program', channel=0, value=1),
                         dict(event_order=3, type='loop_end')])
    q['status'] = 'validated_first_loop'
    return plan_loop_carry(q, b)


class SharedProfile(unittest.TestCase):
    def test_distinct_local_zero_ids_are_not_conflated(self):
        p = fixture(); before = copy.deepcopy(p); out = unify(p)
        self.assertEqual(p, before)
        self.assertEqual(out['first']['notes'][0]['native_program'], 0)
        self.assertEqual(out['loop']['notes'][0]['native_program'], 1)
        self.assertEqual(out['first']['native_programs'], out['loop']['native_programs'])
        self.assertEqual(len(out['first']['native_programs']), 2)
        for which in ('first', 'loop'):
            self.assertEqual(out[which]['controls_and_flow'], p[which]['controls_and_flow'])
            self.assertEqual(out[which]['final_program_state'], p[which]['final_program_state'])

    def test_union_capacity(self):
        p = fixture()
        for which, start, end in [('first', 0, 65), ('loop', 65, 129)]:
            p[which]['notes'] = []
            p[which]['native_programs'] = [dict(native_program=i-start, source_program=0, channel=i//16, lane=i%16, region_ids=[0]) for i in range(start, end)]
        with self.assertRaises(ValueError): unify(p)

    def test_no_loop(self):
        p = fixture(); p['loop'] = None
        self.assertIsNone(unify(p)['loop'])

    def test_wrong_note_identity(self):
        p = fixture(); p['loop']['notes'][0]['channel'] = 1
        with self.assertRaises(ValueError): unify(p)

    def test_changed_region(self):
        p = fixture(); p['loop']['regions'][0]['key_low'] = 1
        with self.assertRaises(ValueError): unify(p)

    def test_missing_region(self):
        p = fixture(); p['loop']['native_programs'][0]['region_ids'] = []
        with self.assertRaises(ValueError): unify(p)

    def test_duplicate_identity(self):
        p = fixture(); p['first']['native_programs'] *= 2
        with self.assertRaises(ValueError): unify(p)

if __name__ == '__main__': unittest.main()
