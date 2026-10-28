import unittest
from layer_note_stream import pack
from layer_score import decode
from layer_loop_profile import unify
from test_layer_loop_profile import fixture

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
if __name__=='__main__':unittest.main()
