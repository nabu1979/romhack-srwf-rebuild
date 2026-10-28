import unittest
from trial_voice_audit import audit
class AuditTests(unittest.TestCase):
 def test_cross_channel(self):
  n=[dict(tick=0,duration=20,program=1,key=60,channel=0,event_order=1),dict(tick=5,duration=20,program=1,key=60,channel=1,event_order=2)]
  r=audit(dict(notes=n,controls_and_flow=[dict(type='bend',tick=10,channel=0,event_order=3)]));self.assertEqual(r['overlap_count'],1);self.assertEqual(r['bend_conflict_count'],1)
 def test_end_is_exclusive(self):
  n=[dict(tick=0,duration=5,program=1,key=60,channel=0,event_order=1),dict(tick=5,duration=20,program=1,key=60,channel=1,event_order=2)]
  self.assertEqual(audit(dict(notes=n,controls_and_flow=[]))['overlap_count'],0)
if __name__=='__main__':unittest.main()
