import unittest
from scsp_loop_boundary import State, step
class BoundaryTests(unittest.TestCase):
    def test_zero_forward_is_not_silence(self):
        s=State(); rows=[]
        for _ in range(8):
            s,r=step(s,0,0,1,4096);rows.append(r)
        self.assertEqual([r[0] for r in rows],[0,0,0,0,1,1,1,1])
        self.assertTrue(all(r[3] for r in rows))
        s,r=step(State(65535,0,True,False),0,0,1,16384)
        self.assertEqual(r[:2],(65535,0));self.assertEqual(s.address,0)
    def test_pingpong_guard_not_wrapped(self):
        s=State();rows=[]
        for _ in range(10):
            s,r=step(s,0,3,3,16384);rows.append(r[:3])
        self.assertEqual(rows,[(0,1,0),(1,2,0),(2,3,0),(2,3,63),
                               (1,2,63),(0,1,63),(0,1,0),(1,2,0),
                               (2,3,0),(2,3,63)])
    def test_forward_guard_and_boundary(self):
        s=State();rows=[]
        for _ in range(6):
            s,r=step(s,1,3,1,16384);rows.append(r[:2])
        self.assertEqual(rows,[(0,1),(1,2),(2,3),(1,2),(2,3),(1,2)])
    def test_large_step_only_one_correction(self):
        s,r=step(State(40,0,True),0,3,3,0)
        self.assertTrue(s.reverse);self.assertEqual(s.address,34)
        self.assertEqual(r[0],65501)
if __name__=='__main__':unittest.main()
