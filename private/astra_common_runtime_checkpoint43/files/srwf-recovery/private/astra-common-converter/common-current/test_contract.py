"""Finite current-lock/freshout guards, writes only the specified fresh directory."""
from pathlib import Path
import argparse,sys
sys.dont_write_bytecode=True
import copy,json,shutil,subprocess
from suite import P,A,ROOT,ENV,verify_sources,checked_path,cache_inventory,canonical,sha,save
from descriptors import canonical_assembly

def rejects(call):
 try:call()
 except (ValueError,FileNotFoundError):return
 raise AssertionError('rejection expected')

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--descriptors',type=Path,required=True);args=ap.parse_args();out=args.out.resolve()
 if out.exists():raise ValueError('fresh guard-test output required')
 lock=verify_sources();out.mkdir(parents=True);checks=[]
 for value in ('../outside','/tmp/outside',123):rejects(lambda:checked_path(value))
 checks.append('relative-path escape/type rejection')
 fixture=out/'cache';fixture.mkdir();(fixture/'a').write_bytes(b'authored synthetic fixture')
 root=sha(canonical(cache_inventory(fixture)));(fixture/'a').write_bytes(b'changed synthetic fixture');assert sha(canonical(cache_inventory(fixture)))!=root
 (fixture/'b').write_bytes(b'extra');assert len(cache_inventory(fixture))==2
 (fixture/'link').symlink_to(fixture/'a');rejects(lambda:cache_inventory(fixture));(fixture/'link').unlink();checks.append('whole-record content/file-set and symlink guard')
 existing=out/'existing';existing.mkdir();r=subprocess.run([sys.executable,str(P/'run.py'),'--mode','host','--out',str(existing)],env=ENV,text=True,capture_output=True);assert r.returncode and 'caller output must be fresh'in r.stderr and not list(existing.iterdir());checks.append('freshout refusal before private input/compile')
 clone=out/'isolated-source-workspace';clone.mkdir();stage=clone/P.relative_to(ROOT)
 for row in lock['sources']:
  src=ROOT/row['path'];dest=clone/row['path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
 for name in ('SOURCE_LOCK.json','lock_id.py'):shutil.copy2(P/name,stage/name)
 def fail_clone(message):
  dest=out/'must-not-exist';r=subprocess.run([sys.executable,str(stage/'run.py'),'--mode','host','--out',str(dest)],env=ENV,text=True,capture_output=True);assert r.returncode and message in r.stderr and not dest.exists(),r.stderr
 header=clone/(A/'common-player-v2/common_player_v2.h').relative_to(ROOT);original=header.read_bytes();header.write_bytes(original+b'\n/* deliberate synthetic hash fault */\n');fail_clone('locked source changed');header.write_bytes(original);checks.append('production source mutation rejected before output allocation')
 original=(stage/'SOURCE_LOCK.json').read_bytes();(stage/'SOURCE_LOCK.json').write_bytes(original+b' ');fail_clone('current source-lock identity changed');(stage/'SOURCE_LOCK.json').write_bytes(original);checks.append('lock identity mutation rejected before parsing/output allocation')
 descriptors=args.descriptors.resolve();data=(descriptors/'streams.S').read_bytes();expected=lock['golden']['descriptor_sha256']['streams.S'];assert sha(canonical_assembly(data,descriptors))==expected
 for work in (Path('/tmp/restore-one'),Path('/tmp/a different root')):
  dest=work/'scratch-generated';rewritten=data.decode().replace(str(descriptors),str(dest)).replace(str(ROOT),str(work)).encode();assert sha(canonical_assembly(rewritten,dest,work))==expected
 for old,new in ((b'.balign 4',b'.balign 8'),(b'r0_first',b'r0_wrong'),(b'@progbits',b'@nobits')):
  assert old in data;changed=data.replace(old,new,1);assert sha(canonical_assembly(changed,descriptors))!=expected
 checks.append('two relocated workspace normalizations and three nonpath mutations')
 verify_sources();save(out/'contract.json',dict(status='PASS_CURRENT_LOCK_AND_OUTPUT_CONTRACT',checks=checks,private_inputs_copied=False,external_operations=False,limits=['Source lock is a trusted package identity, not security against an attacker rewriting both code and trust anchor.','Static read/compile fixture validation, not actual hardware/media/audio acceptance.']));print('PASS current lock guards',len(checks))
if __name__=='__main__':main()
