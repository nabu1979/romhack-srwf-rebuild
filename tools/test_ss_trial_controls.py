"""Independent equation checks for prototype C controls, not native execution."""
import unittest,math,json
from pathlib import Path
from ss_control_analysis import midi_pan_to_scsp
from ss_reference_envelope import attenuation_gain
class Tests(unittest.TestCase):
 def test_pan_all_values(self):
  for value in range(128):self.assertEqual(31-value//4 if value<64 else value//4-16,midi_pan_to_scsp(value))
 def test_fixed_gain_error_bound(self):
  for attenuation in range(1024):
   integer=((((attenuation&63)^127)<<14)//127)>>(attenuation>>6)
   exact=float(attenuation_gain(attenuation))/float(attenuation_gain(0))*16384
   self.assertGreaterEqual(exact,integer);self.assertLess(exact-integer,1)
 def test_lfo_declared_approximation(self):
  self.assertLess(abs(26415*1000000/2**32-6.15),.001)
  low=1200*math.log2((32768-127*8)/32768);high=1200*math.log2((32768+127*8)/32768)
  self.assertLess(abs(low+55),1);self.assertLess(abs(high-55),3)
 def test_private_all_note_tl(self):
  p=Path('srwf-work/private');a=p/'native_trial_data/source_tables.json';b=p/'ss_control_semantics.json'
  if not a.exists()or not b.exists():self.skipTest('private original-derived fixtures unavailable')
  tables=json.loads(a.read_text());notes=json.loads(b.read_text())['note_snapshots'];self.assertEqual(len(notes),1712)
  for n in notes:
   base=255-n['total_level']+n['volume_bias'];raw=(tables['velocity'][0]['lookup'][n['raw_velocity']]*base)>>8;raw=(raw*n['channel_state']['combined_volume'])>>6
   self.assertEqual(255-min(255,raw),n['volume_plan_at_sequence_volume_128']['scsp_total_level'])
if __name__=='__main__':unittest.main()
