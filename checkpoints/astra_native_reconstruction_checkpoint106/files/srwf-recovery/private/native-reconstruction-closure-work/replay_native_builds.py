"""Fresh local builds after offline restore/private candidate recovery. No media/GUI/network."""
from pathlib import Path
import argparse,subprocess,json,hashlib,shutil
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 if not __debug__:raise RuntimeError('Assertions required')
 ap=argparse.ArgumentParser();ap.add_argument('--workspace',type=Path,required=True);a=ap.parse_args();root=a.workspace.resolve();n=root/'srwf-recovery/private/native-entry-reconstruction'
 # Source restore evidence directories already exist. Never weaken builders' fresh-output guard.
 builds=[('build.py','replay-full65',['build-01'],[]),('build_compact.py','replay-compact31',['compact31'],[]),('build_compact32_diagnostic.py','replay-compact32',['compact32-diagnostic-core','compact32-eon-diagnostic','compact32-dry-diagnostic'],['--diagnostic-admit-record32'])]
 for _,fresh,targets,_ in builds:
  if (n/fresh).exists() or any((n/t/'FCORE.BIN').exists()for t in targets):raise ValueError('Source-only fresh replay required; generated binary already exists')
 allrows=[]
 for script,fresh,targets,extra in builds:
  out=n/fresh;subprocess.run(['python',str(n/script),'--out',str(out),*extra],cwd=root,check=True)
  actual=json.loads((out/'build.json').read_text());h=sha((out/'FCORE.BIN').read_bytes())
  for target in targets:
   dest=n/target;expected=json.loads((dest/'build.json').read_text())
   if h!=actual['resident_sha256'] or h!=expected['resident_sha256']:raise ValueError('Fresh core differs from saved source-bound evidence: '+target)
  proof=[]
  for name,_,_ in json.loads((n/'compact31/generic-objects-proof.json').read_text()):
   data=(out/name).read_bytes();full=(n/'replay-full65'/name).read_bytes()
   if data!=full:raise ValueError('Generic full65/compact object mismatch: '+name)
   proof.append([name,sha(data),True])
  if len(proof)!=31:raise ValueError('Generic object cardinality')
  (out/'generic-objects-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
  names=['FCORE.BIN','resident.elf','resident.ld','build.json','generic-objects-proof.json','assets.c','streams.S']+[p.name for p in out.glob('*.o')]+[p.name for p in out.glob('profile-*.c')]
  for target in targets:
   dest=n/target
   # Historical build provenance preserved separately; new report is never called historical.
   shutil.copyfile(dest/'build.json',dest/'saved-build-evidence.json')
   for name in names:shutil.copyfile(out/name,dest/name)
  allrows.append({'source':script,'fresh_output':str(out.relative_to(root)),'installed_targets':targets,'resident_sha256':h,'generic_objects_exact_full65':31})
 report={'status':'PASS_FRESH_NATIVE_BUILDS_SAVED_CORE_EQUALITY','builds':allrows,'not_claimed':['loader/game/emulator/audio acceptance','recovered old-v5 policy','full65 media capacity'],'private_generated_outputs_not_for_source_save':True}
 (n/'fresh-native-replay.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
