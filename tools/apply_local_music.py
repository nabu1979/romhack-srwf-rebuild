#!/usr/bin/env python3
"""Original-input local builder. No asset downloads; no original writes.
Profiles are reviewed build contracts, not arbitrary song-index replacements.
"""
import argparse, hashlib, importlib.util, json, os, shutil, subprocess, sys
from pathlib import Path
from disc_inventory import inventory

def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()

def checked(p, expected):
 if digest(p)!=expected: raise ValueError('revision/hash mismatch: '+str(p))

def run(args,cwd):
 print('+ '+ ' '.join(map(str,args)),flush=True)
 subprocess.run(list(map(str,args)),cwd=cwd,check=True)

def extract(raw, spec, output):
 rows={r['path']:r for r in inventory(raw)['entries'] if not r['directory']}
 output.mkdir(parents=True)
 with raw.open('rb') as f:
  for name, sha in spec.items():
   r=rows[name]; data=bytearray()
   for lba in range(r['lba'],r['lba']+(r['size']+2047)//2048):
    f.seek(lba*2352);s=f.read(2352)
    if len(s)!=2352:raise ValueError('short sector')
    if s[15]==1:data.extend(s[16:2064])
    elif s[15]==2 and s[16:20]==s[20:24] and not s[18]&32:data.extend(s[24:2072])
    else:raise ValueError('unsupported sector')
   data=bytes(data[:r['size']])
   if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('extracted file identity: '+name)
   (output/name).write_bytes(data)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--ps',type=Path,required=True,help='original PS F CHD or raw BIN')
 p.add_argument('--ss',type=Path,required=True,help='original SS F CHD or raw BIN')
 p.add_argument('--work',type=Path,required=True,help='NEW directory, never an existing folder')
 p.add_argument('--zig',required=True);p.add_argument('--chdman');p.add_argument('--chd',action='store_true')
 p.add_argument('--profile',type=Path,default=Path(__file__).resolve().parents[1]/'profiles/local-build.json')
 p.add_argument('--check-only',action='store_true',help='check dependencies/input hashes without writing')
 a=p.parse_args();source=Path(__file__).resolve().parents[1];profile=json.loads(a.profile.read_text())
 if profile['id']!='psf-mio-battle-v007' or profile['target_entry']!=14:raise ValueError('unsupported reviewed backend/profile')
 if not shutil.which('nm'):raise ValueError('nm must already be installed')
 if importlib.util.find_spec('numpy') is None:raise ValueError('NumPy must already be installed')
 zig=shutil.which(a.zig)
 if not zig:raise ValueError('Zig executable not found')
 if subprocess.check_output([zig,'version'],text=True).strip()!=profile['requirements']['zig']:raise ValueError('Zig version mismatch')
 needs_chd=a.chd or any(x.suffix.lower()=='.chd' for x in [a.ps,a.ss])
 chd=shutil.which(a.chdman) if a.chdman else None
 if needs_chd and not chd:raise ValueError('CHD requires an already installed chdman; no automatic install')
 inputs={k:v.resolve(strict=True) for k,v in [('ps',a.ps),('ss',a.ss)]}
 for k,path in inputs.items():checked(path,profile['inputs'][k]['chd_sha256' if path.suffix.lower()=='.chd' else 'raw_sha256'])
 if a.check_only:print('Dependencies and both original identities verified; no files written.');return
 work=a.work.resolve()
 if work.exists():raise ValueError('work directory must not exist; originals and previous outputs are never replaced')
 work.mkdir(parents=True);root=work/'srwf-work';root.mkdir()
 for d in ['tools','driver']:shutil.copytree(source/d,root/d,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 (root/'manifests').mkdir();(root/'manifests/music-trial.json').write_text(json.dumps(profile['identity'],ensure_ascii=False))
 for k,path in inputs.items():
  dest=root/'private/inputs'/('ps-f' if k=='ps' else 'ss-f');dest.mkdir(parents=True)
  raw=dest/'disc.bin'
  if path.suffix.lower()=='.chd':run([chd,'extractcd','-i',path,'-o',dest/'disc.cue','-ob',raw],root)
  else:raw.symlink_to(path) # read-only consumer; no copy or mutation of originals
  checked(raw,profile['inputs'][k]['raw_sha256']);extract(raw,profile['inputs'][k]['files'],dest/'files')
 py=sys.executable;tool=lambda n:root/'tools'/n
 for n,args in [('ss_convert_trial.py',['--root',root,'--output',root/'private/converted_mio_trial']),('ss_control_analysis.py',['--root',root]),('ss_envelope_plan.py',['--root',root]),('trial_vab.py',['--root',root,'--priority','0'])]:run([py,tool(n),*args],root)
 run([py,tool('ss_prepare_native_trial.py')],work)
 output=root/'private/output';output.mkdir();vh=output/'trial.vh'
 run([py,tool('trial_reverb_ab.py'),'--root',root,'--out',vh],root)
 from psf_trial_archive import build
 arc,report=build((root/'private/inputs/ps-f/files/BGM.BIN').read_bytes(),profile['target_entry'],vh.read_bytes(),(root/'private/vab_staging/trial.vb').read_bytes())
 archive=output/'BGM.BIN';archive.write_bytes(arc)
 run([py,tool('build_psf_resident.py'),'--zig',zig,'--archive',archive,'--entry',str(profile['target_entry']),'--out',output/'resident'],root)
 raw=output/'SRW_F_LOCAL.bin'
 run([py,tool('psf_trial_media.py'),'--archive',archive,'--resident',output/'resident','--out',raw],root)
 checked(raw,profile['expected_raw_sha256'])
 cue=raw.with_suffix('.cue');cue.write_text('FILE "SRW_F_LOCAL.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n')
 receipt={'profile':profile['id'],'source_hashes':{k:digest(v) for k,v in inputs.items()},'output_raw_sha256':digest(raw),'originals_untouched':True,'runtime_verified':False,'limits':profile['limits']}
 if a.chd:
  out=raw.with_suffix('.chd');run([chd,'createcd','-i',cue,'-o',out],root);run([chd,'verify','-i',out],root);receipt['chd_sha256']=digest(out)
 (output/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
 print('Verified output: '+str(output))
if __name__=='__main__':main()
