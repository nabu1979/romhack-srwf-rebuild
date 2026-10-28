import unittest
from layer_continuation import expand, carried_controls
from layer_loop_profile import unify
from ss_layer_plan import plan_loop_carry
from test_ss_layer_plan import bank, region, note, seq


def fixture():
    before = dict(note(0), tick=10, duration=25)
    after = dict(note(3), tick=10, duration=25)
    q = seq([before, after], [dict(type='controller', event_order=1, tick=10, channel=0, controller=7, value=80),
        dict(type='loop_start', event_order=2, tick=10),
        dict(type='bend', event_order=4, tick=15, channel=0, value=70),
        dict(type='loop_end', event_order=5, tick=20)])
    q['status'] = 'validated_first_loop'
    return unify(plan_loop_carry(q, bank([region(10, 0, 127)])))


class Continuation(unittest.TestCase):
    def test_same_tick_boundary_and_crossing_gate(self):
        rows = expand(fixture(), loop_start_tick=10, end_tick=20, traversals=3)
        notes = [r for r in rows if r['type'] == 'note']
        self.assertEqual([(r['traversal'], r['event_order'], r['tick'], r['gate_due']) for r in notes],
                         [(0,0,10,35), (0,3,10,35), (1,3,20,45), (2,3,30,55)])
        cc = [r for r in rows if r['type'] == 'controller']
        self.assertEqual(len(cc), 1)
        snapshots = carried_controls(rows)
        self.assertEqual(snapshots[0]['state'], dict(controllers={}, bend=None))
        self.assertEqual(snapshots[-1]['state'], dict(controllers={7:80}, bend=70))

    def test_unified_profile_required(self):
        p=fixture(); p['loop']['native_programs']=[]
        with self.assertRaises(ValueError): expand(p, loop_start_tick=10,end_tick=20,traversals=2)

    def test_intro_contamination_refused(self):
        p=fixture();p['loop']['notes'].append(p['first']['notes'][0])
        with self.assertRaises(ValueError): expand(p,loop_start_tick=10,end_tick=20,traversals=2)

    def test_bound(self):
        with self.assertRaises(ValueError): expand(fixture(),loop_start_tick=10,end_tick=20,traversals=17)

if __name__ == '__main__': unittest.main()
