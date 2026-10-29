"""Synthetic current-entry negative tests; writes only to caller's fresh output."""
from pathlib import Path
import argparse,json,os,shutil,subprocess,sys
sys.dont_write_bytecode=True
import run as r

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out.resolve()
 if out.exists():raise ValueError('test output must be fresh')
 lock=r.verify();out.mkdir(parents=True);checks=[]
 for name in('../escape','/absolute',17):
  try:r.safe_path(name)
  except ValueError:pass
  else:raise AssertionError('bad path accepted')
 checks.append('invalid relative/type/absolute source paths refused')
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='')
 def invoke(script,dest):return subprocess.run([sys.executable,str(script),'--out',str(dest)],env=env,text=True,capture_output=True)
 result=invoke(r.P/'run.py',out)
 assert result.returncode and 'fresh output required'in result.stderr;checks.append('existing output refused before private input or conversion')
 # No source original/cache is supplied to this mutation workspace.
 work=out/'source-copy'
 for row in lock['files']:
  dst=work/row['path'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(r.ROOT/row['path'],dst)
 for n in('SOURCE_LOCK.json','lock_id.py'):shutil.copyfile(r.P/n,work/r.REL/n)
 target=work/'srwf-recovery/private/astra-common-converter/common-batch-v4/record9.py';before=target.read_bytes();target.write_bytes(before+b'\n# mutation\n')
 dest=out/'must-not-exist';result=invoke(work/r.REL/'run.py',dest)
 assert result.returncode and 'source-lock content'in result.stderr and not dest.exists();checks.append('production source mutation refused before output allocation')
 target.write_bytes(before);mf=work/r.REL/'SOURCE_LOCK.json';mf.write_bytes(mf.read_bytes()+b' ');result=invoke(work/r.REL/'run.py',dest)
 assert result.returncode and 'source-lock identity changed'in result.stderr and not dest.exists();checks.append('lock mutation refused before parsing or private reads')
 f=out/'synthetic-inventory';f.mkdir();(f/'one').write_bytes(b'owned synthetic example');items=r.inventory(f);assert len(items)==1
 (f/'link').symlink_to('one')
 try:r.inventory(f)
 except ValueError:pass
 else:raise AssertionError('symlink accepted')
 (f/'link').unlink();(f/'directory').mkdir()
 try:r.inventory(f)
 except ValueError:pass
 else:raise AssertionError('record directory accepted')
 checks.append('generated record symlink/directory refused')
 r.verify();report=dict(status='PASS_CURRENT_CONVERTER_CONTRACT',checks=checks,private_originals_or_cache_copied=False,external_operations=False);r.save(out/'contract.json',report);print(json.dumps(report))
if __name__=='__main__':main()
