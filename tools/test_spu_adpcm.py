import math,unittest
from spu_adpcm import *
class CodecTests(unittest.TestCase):
 def test_known_nibbles(self):
  x,_=decode_block(bytes([12,0,0x8f])+bytes(13));self.assertEqual(x[:2],[-1,-8])
 def test_silence(self):
  b,h,e=encode_block([0]*28);self.assertEqual(decode_block(b)[0],[0]*28);self.assertEqual(e,0)
 def test_sine(self):
  pcm=[round(20000*math.sin(i*.17)) for i in range(280)];data,_=encode_oneshot(pcm,1000);out=decode_playback(data,280)
  rmse=math.sqrt(sum((a-b)**2 for a,b in zip(pcm,out))/280);self.assertLess(rmse,1500)
 def test_impulse(self):
  pcm=[32767]+[0]*27;b,h,e=encode_block(pcm);out,_=decode_block(b);self.assertLess(sum(x*x for x in out[1:]),100000000)
 def test_saturation(self):
  out,_=decode_block(bytes([0x40,0])+bytes([0x77]*14),(32767,32767));self.assertTrue(all(-32768<=x<=32767 for x in out))
 def test_reject_clipping(self):
  with self.assertRaises(ValueError):encode_block([40000]*28)
 def test_invalid_headers(self):
  for b in [bytes(15),bytes([0x50])+bytes(15),bytes([13])+bytes(15),bytes([0,128])+bytes(14)]:
   with self.assertRaises(ValueError):decode_block(b)
 def test_loop_phase(self):
  pcm=list(range(100));expanded,p=prepare_loop(pcm,13,50,10000)
  self.assertEqual(p['leading_silence_frames'],0);self.assertEqual(p['total_frames']%28,0)
  expected=lambda t:pcm[t] if t<13 else pcm[13+(t-13)%37]
  for t in range(p['total_frames']*3):
   actual=expanded[t] if t<p['total_frames'] else expanded[p['loop_start_frame']+(t-p['loop_start_frame'])%p['loop_frames']]
   self.assertEqual(actual,expected(t))
 def test_short_loop(self):
  x,p=prepare_loop([1,2,3,4],1,3,100);self.assertEqual(x[:8],[1,2,3,2,3,2,3,2])
 def test_history_independence(self):
  pcm=[round(10000*math.sin(i*.4)) for i in range(80)];data,p=encode_loop(pcm,11,40,10000)
  out=decode_playback(data,p['total_frames']+2*p['loop_frames']);s=p['loop_start_frame'];n=p['loop_frames']
  self.assertEqual(out[s:s+n],out[s+n:s+2*n]);self.assertEqual(out[s:s+n],out[s+2*n:s+3*n])
 def test_budget(self):
  with self.assertRaises(ValueError):loop_plan(10000,1,9998,10)
 def test_oneshot_silence(self):
  data,p=encode_oneshot([10000]*29,100);out=decode_playback(data,280);self.assertEqual(out[56:],[0]*224)
 def test_oneshot_retires_instead_of_silent_loop(self):
  data,p=encode_oneshot([10000]*29,100)
  self.assertEqual(data[-16:],bytes([0,1])+bytes(14))
  self.assertTrue(p['natural_stop']);self.assertEqual(p['terminal_flags'],1)
  old=data[:-15]+bytes([7])+data[-14:]
  self.assertEqual(decode_playback(old,280),decode_playback(data,280))
  self.assertFalse(data[-15]&2);self.assertTrue(old[-15]&2)
if __name__=='__main__':unittest.main(verbosity=2)
