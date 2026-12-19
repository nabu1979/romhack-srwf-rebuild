"""Small installer negative checks; only synthetic authored text."""
from pathlib import Path
import tempfile,json,hashlib,subprocess,sys,unittest
SCRIPT=Path(__file__).with_name('restore_sources.py')
sha=lambda b:hashlib.sha256(b).hexdigest()
class RestoreTests(unittest.TestCase):
 def fixture(self,root):
  bundle=root/'bundle';base=root/'base';bundle.mkdir();base.mkdir()
  (base/'hello.py').write_text('x=1\n');raw=(base/'hello.py').read_bytes()
  d={'files':[{'restore_path':'hello.py','bytes':len(raw),'sha256':sha(raw)}]}
  p=bundle/'BASE_SOURCE_REFERENCES.json';p.write_text(json.dumps(d));r=p.read_bytes()
  m={'files':[{'path':p.name,'bytes':len(r),'sha256':sha(r)}]};p=bundle/'CHECKPOINT_MANIFEST.json';p.write_text(json.dumps(m));return bundle,base,sha(p.read_bytes())
 def run_case(self,kind):
  with tempfile.TemporaryDirectory()as t:
   root=Path(t);b,base,h=self.fixture(root);out=root/'out'
   if kind=='hash':(base/'hello.py').write_text('x=2\n')
   if kind=='manifest':h='0'*64
   if kind=='existing':out.mkdir()
   r=subprocess.run([sys.executable,str(SCRIPT),'--bundle',str(b),'--base-workspace',str(base),'--manifest-sha256',h,'--out',str(out)],capture_output=True,text=True)
   self.assertNotEqual(r.returncode,0)
   self.assertFalse((out/'hello.py').exists())
 def test_bad_dependency_no_partial_write(self):self.run_case('hash')
 def test_bad_manifest_no_partial_write(self):self.run_case('manifest')
 def test_existing_destination_refused(self):self.run_case('existing')
if __name__=='__main__':unittest.main()
