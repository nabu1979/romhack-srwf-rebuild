import difflib,unittest
from restore_sources import apply_diff
class PatchTests(unittest.TestCase):
 def patch(self,a,b):return ''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='base',tofile='result')).encode()
 def test_replace(self):self.assertEqual(apply_diff(b'a\nb\nc\n',self.patch('a\nb\nc\n','a\nx\nc\n')),b'a\nx\nc\n')
 def test_append(self):self.assertEqual(apply_diff(b'a\n',self.patch('a\n','a\nb\n')),b'a\nb\n')
 def test_empty(self):self.assertEqual(apply_diff(b'',self.patch('','x\n')),b'x\n')
 def test_delete(self):self.assertEqual(apply_diff(b'x\n',self.patch('x\n','')),b'')
 def test_wrong_context(self):
  with self.assertRaises(ValueError):apply_diff(b'z\n',self.patch('a\n','b\n'))
 def test_malformed(self):
  with self.assertRaises(ValueError):apply_diff(b'x\n',b'invalid\n')
if __name__=='__main__':unittest.main()
