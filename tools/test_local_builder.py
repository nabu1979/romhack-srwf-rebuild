import hashlib, tempfile, unittest
from pathlib import Path
from apply_local_music import checked
from package_local_builder import collect, safe_read
ROOT=Path(__file__).resolve().parents[1]
class Guards(unittest.TestCase):
 def test_hash(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'input';p.write_bytes(b'owned-test')
   checked(p,hashlib.sha256(b'owned-test').hexdigest())
   with self.assertRaises(ValueError):checked(p,'0'*64)
   self.assertEqual(p.read_bytes(),b'owned-test')
 def test_sources(self):
  b,j=collect(ROOT)
  self.assertIn('tools/apply_local_music.py',b)
  self.assertIn('profiles/local-build.json',b)
  self.assertFalse(any(p.startswith('private/') or p.endswith(('.bin','.chd','.wav','.adpcm','.sfsc')) for p in b))
  self.assertFalse(any('/test_' in p for p in b))
 def test_path_escape(self):
  with self.assertRaises(ValueError):safe_read(ROOT,'../README.md')
if __name__=='__main__':unittest.main()
