import unittest
from source_tempo_state import TempoState, Segment, increment

class SourceTempo(unittest.TestCase):
    def state(self, **kw):
        args=dict(ppqn=480,loop_index=0,current_index=0,remaining_q8=512)
        args.update(kw)
        return TempoState([Segment(3,480000),Segment(4,240000)],**args)

    def test_strict_borrow_not_zero(self):
        s=self.state()
        self.assertFalse(s.step()['transition'])
        self.assertEqual(s.remaining_q8,0)
        self.assertTrue(s.step()['transition'])
        self.assertEqual(s.current_index,1)

    def test_underflow_discard_and_increment_order(self):
        s=self.state(remaining_q8=1)
        r=s.step()
        self.assertEqual(r,dict(transition=True,segment=1,decrement_q8=512,
                               note_path_increment_q8=1024,remaining_q8=1024))
        self.assertFalse(s.step()['transition'])
        self.assertEqual(s.remaining_q8,0)

    def test_zero_duration_only_one_transition_per_call(self):
        s=TempoState([Segment(1,480000),Segment(0,240000),Segment(5,480000)],
                    ppqn=480,loop_index=1,current_index=0,remaining_q8=0)
        self.assertEqual(s.step()['segment'],1)
        self.assertEqual(s.remaining_q8,0)
        self.assertEqual(s.step()['segment'],2)
        self.assertEqual(s.remaining_q8,1280)

    def test_independent_pointer_wrap(self):
        s=self.state(current_index=1,remaining_q8=0)
        self.assertEqual(s.step()['segment'],0)
        self.assertEqual(s.remaining_q8,768)

    def test_note_loop_does_not_reset_tempo(self):
        a=self.state(remaining_q8=2000)
        b=self.state(remaining_q8=2000)
        results=[]
        for call in range(9):
            # External note loop boundaries deliberately perform no tempo op.
            if call in (1,3,4,7):
                note_pointer=0
            results.append(a.step())
        self.assertEqual(results,[b.step() for _ in range(9)])

    def test_integer_division_order(self):
        self.assertEqual(increment(331491,480),512000//(331491//480))
        self.assertNotEqual(increment(331491,480),(512000*480)//331491)

    def test_snapshot_required_and_bounds(self):
        with self.assertRaises(TypeError):
            TempoState([Segment(1,480000)],ppqn=480,loop_index=0,current_index=0)
        for kw in (dict(remaining_q8=-1),dict(loop_index=2),dict(current_index=True)):
            with self.assertRaises(ValueError):self.state(**kw)
        with self.assertRaises(ValueError):
            TempoState([Segment(1<<24,480000)],ppqn=480,loop_index=0,current_index=0,remaining_q8=0)

if __name__=='__main__':unittest.main()
