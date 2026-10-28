"""Notebook cells in a mocked UI/subprocess environment; no Colab/network/install."""
import ast,base64,hashlib,io,json,sys,tempfile,types,unittest,zipfile,shutil
from pathlib import Path
from unittest.mock import patch
NB=json.loads((Path(__file__).resolve().parents[1]/'notebooks/SRWF_local_build.ipynb').read_text())
class Widget:
 def __init__(self,*a,**kw):self.__dict__.update(kw);self.value=None
 def on_click(self,f):self.handler=f
 def __enter__(self):return self
 def __exit__(self,*a):pass
class Notebook(unittest.TestCase):
 def test_syntax_and_payload(self):
  for c in NB['cells']:
   if c['cell_type']!='code':continue
   self.assertIsNone(c['execution_count']);self.assertEqual(c['outputs'],[])
   tree=ast.parse(''.join(c['source']))
   for n in ast.walk(tree):
    if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id=='PAYLOAD' for t in n.targets):
     data=base64.b64decode(ast.literal_eval(n.value));z=zipfile.ZipFile(io.BytesIO(data));self.assertIsNone(z.testzip())
     inv=json.loads(z.read('srwf-work/SOURCE_INVENTORY.json'))
     for x in inv['files']:self.assertEqual(hashlib.sha256(z.read('srwf-work/'+x['path'])).hexdigest(),x['sha256'])
 def test_direct_paths_without_selection_state(self):
  with tempfile.TemporaryDirectory() as t:
   home=Path(t);folder=home/'Projects/romhack-srwf-rebuild/game-images';folder.mkdir(parents=True)
   for name,size in [('Super Robot Taisen F (JP).chd',327228438),('Super Robot Taisen F (Japan) (Rev B) (21M).chd',363841443)]:
    with (folder/name).open('wb') as f:f.truncate(size)
   src=''.join(NB['cells'][5]['source']).replace("Path('/content/drive/MyDrive')",'TEST_HOME')
   ns={'TEST_HOME':home};exec(compile(src,'direct','exec'),ns)
   self.assertEqual(set(ns['selected']),{'ps','ss'})
   (folder/'Super Robot Taisen F (JP).chd').unlink()
   with self.assertRaises(RuntimeError):exec(compile(src,'missing','exec'),ns)
 def test_output_copy_and_collision(self):
  with tempfile.TemporaryDirectory() as t:
   home=Path(t)/'drive';home.mkdir();content=Path(t)/'content';content.mkdir()
   fake_shutil=types.SimpleNamespace(copyfileobj=shutil.copyfileobj,disk_usage=lambda _:types.SimpleNamespace(free=5*1024**3))
   def run(cmd,check):
    out=Path(cmd[cmd.index('--work')+1])/'srwf-work/private/output';out.mkdir(parents=True)
    (out/'SRW_F_LOCAL.chd').write_bytes(b'own dummy data')
    (out/'receipt.json').write_text(json.dumps({'chd_sha256':hashlib.sha256(b'own dummy data').hexdigest()}))
   ns={'selected':{'ps':'PS original','ss':'SS original'},'shutil':fake_shutil,'Path':Path,'ROOT':content,'HOME':home,'sys':sys,'ZIG':'zig','CHDMAN':'chdman','subprocess':types.SimpleNamespace(run=run),'hashlib':hashlib}
   folder=home/'Projects/romhack-srwf-rebuild/game-images';folder.mkdir(parents=True)
   for name,size in [('Super Robot Taisen F (JP).chd',327228438),('Super Robot Taisen F (Japan) (Rev B) (21M).chd',363841443)]:
    with (folder/name).open('wb') as f:f.truncate(size)
   ns.pop('selected') # Generation must not depend on the former widget variable.
   src=''.join(NB['cells'][7]['source']).replace("Path('/content')",'TEST_CONTENT').replace("Path('/content/drive/MyDrive')",'TEST_HOME');ns['TEST_CONTENT']=content;ns['TEST_HOME']=home
   exec(compile(src,'copy','exec'),ns)
   dst=ns['DEST'];self.assertTrue((dst/'COMPLETE.json').exists());self.assertFalse(list(dst.glob('*.partial')))
   self.assertEqual((dst/'SRW_F_LOCAL.chd').read_bytes(),b'own dummy data')
   # Same timestamp destination already exists: mkdir must refuse overwriting.
   with self.assertRaises(FileExistsError):dst.mkdir(parents=True,exist_ok=False)
 def test_no_widget_or_prompt_dependency(self):
  src=''.join(NB['cells'][5]['source'])+' '.join(NB['cells'][7]['source'])
  self.assertNotIn('ipywidgets',src);self.assertNotIn('input(',src);self.assertNotIn('on_click',src)
if __name__=='__main__':unittest.main()
