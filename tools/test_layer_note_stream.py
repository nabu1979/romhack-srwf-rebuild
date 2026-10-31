import unittest
from layer_note_stream import pack
from layer_score import decode
from layer_loop_profile import unify
from test_layer_loop_profile import fixture
from ss_layer_plan import plan_loop_carry
from test_ss_layer_plan import bank, region, note, seq

class NoteStreams(unittest.TestCase):
    def build(self,pitches=None):
        plans=unify(fixture())
        for phase in (plans['first'],plans['loop']):
            for c in phase['controls_and_flow']: c['tick']=2
        return pack(plans,{(0,60):4096,(1,60):3000}if pitches is None else pitches,
                    program_count=2,ppqn=480,loop_start_tick=0,end_tick=30)
    def test_separate_program_resolution_without_tempo(self):
        p=self.build();a=decode(p['first'],profile=p['profile'])[1];b=decode(p['steady'],profile=p['profile'])[1]
        self.assertEqual(a[0]['region'],0);self.assertEqual(b[0]['region'],1)
        self.assertEqual(a[0]['pitch'],4096);self.assertEqual(b[0]['pitch'],3000)
        self.assertEqual(a[0]['duration'],b[0]['duration'])
        self.assertFalse(any(r['type']=='tempo'for r in a+b))
    def test_missing_pitch_no_fallback(self):
        with self.assertRaises(ValueError):self.build({(0,60):4096})
    def test_bad_pitch_no_clamping(self):
        with self.assertRaises(ValueError):self.build({(0,60):4096,(1,60):16384})
    def test_groups_derive_source_order_not_tick(self):
        q=seq([note(1),note(2)])
        plans=unify(plan_loop_carry(q,bank([region(10,0,127),region(42,0,127)])))
        p=pack(plans,{(0,60):4096,(1,60):4096},program_count=1,ppqn=480,loop_start_tick=None,end_tick=30)
        self.assertEqual(p['first_groups'],bytes([2,0,2,0]))
        # Same tick/key/duration is still TWO source groups.
        self.assertIsNone(p['steady'])
        plans['first']['notes'][1]['layer_index']=0
        with self.assertRaises(ValueError):
            pack(plans,{(0,60):4096,(1,60):4096},program_count=1,ppqn=480,loop_start_tick=None,end_tick=30)

    def test_silent_exact_source_order_without_fake_events(self):
        q=seq([note(0,100),note(1,60),note(2,100),note(3,60)])
        plans=unify(plan_loop_carry(q,bank([region(10,0,60)])))
        self.assertEqual(len(plans['first']['notes']),2)
        self.assertEqual(len(plans['first']['silent_notes']),2)
        p=pack(plans,{(0,60):4096},program_count=1,ppqn=480,loop_start_tick=None,end_tick=30)
        self.assertEqual([x['before_event_index']for x in p['first_silent']],[0,1])
        self.assertEqual([x['key']for x in p['first_silent']],[100,100])
        self.assertEqual(len(decode(p['first'],profile=p['profile'])[1]),2)
        # Diagnostic program metadata must not alter the emitted silent timer.
        plans['first']['silent_notes'][0]['program']=99
        self.assertEqual(pack(plans,{(0,60):4096},program_count=1,ppqn=480,loop_start_tick=None,end_tick=30),p)

if __name__=='__main__':unittest.main()
