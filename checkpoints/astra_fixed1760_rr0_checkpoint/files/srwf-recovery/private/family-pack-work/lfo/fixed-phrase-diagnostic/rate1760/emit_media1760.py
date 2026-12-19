"""Private disposable diagnostic disc emitter. Never publishes or launches GUI.

Hard-gated to independently reviewed exact source/link, waveform and dry-model
identities. Every output sector is reread against the in-memory validated plan.
This is not allocator, SE/reverb, playback, listening or quality acceptance.
"""
from pathlib import Path
import argparse,hashlib,json,sys
import route1760 as rate
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent));import route_plan as route
PRIVATE=route.ROOT/'srwf-recovery/private';N=PRIVATE/'native-entry-reconstruction';BUILD=P/'linked-diagnostic-v1';DRY=P/'dry-v1'
sys.path[:0]=[str(PRIVATE/'astra-common-converter/all65-package'),str(N/'loader'),str(N/'compact31')]
import disc_layout_compact as disc
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def main():
 if not __debug__:raise RuntimeError('optimized Python refused: downstream assertions required')
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();out=args.out.resolve()
 need(P.resolve() in out.parents and not out.exists(),'fresh private media path')
 for name,h in {'prepare_dry1760.py':'94f06bc11ee1befb2c4c6b17d3eae1a1264e3adc31d188d0aa0d0bf21f9e8aed',
   'generate1760.py':'69f71f99c258fc104d2bd81cf0450f4146e660cc8f290cb2111a1e0699bc529f',
   'pinned_spu1760.py':'5ba2dd2a0948bf5276085da7ad10e3a6d92b5e7ce756e06c9dc75e25a95a1035',
   'route1760.py':'acad6e85597fff15a53c4a6872ee34853291f3ff3d77b647c43db08fcebf2238',
   'build_rate1760.py':'d926638ab0217adf7c57ecf259a8409d3e52b1701f2067bdd4f75350e016fcbe',
   'test_generator1760.py':'e331c62912d12b0d5ccf10c6071034933d7e5fa9e0ba1c8086e895b718c062d6'}.items():need(sha((P/name).read_bytes())==h,'reviewed source '+name)
 need(sha((BUILD/'build.json').read_bytes())=='2805ef2147d4744e599ec046fadd3e4115ed97e5e86697d398db3d35dde11534','reviewed build report')
 dry=json.loads((DRY/'media-preparation.json').read_text());tests=json.loads((DRY/'loader-test-report.json').read_text());b=json.loads((BUILD/'build.json').read_text())
 need(tests['status']=='PASS_EXACT_DRY_LOADER_MODEL' and len(tests['cases'])==19,'exact dry matrix')
 need(dry['candidate_identity']==b['candidate_identity']=='a641ad30e8e3b2921a7ff84457e8a2befd5665248b272047ffd33c3908e4934e','candidate identity')
 need(dry['resident_bound_sha256']==tests['resident_sha256']=='2efee864d2303e096c4e99763b92aa665584c17c89f7f4c235c5be291cc44093','bound identity')
 need(dry['wrapper_sha256']==tests['wrapper_sha256']=='e8512b5aedd0450f0962a66be1204646c65528affd9d46f8491aac1b1486ec68','wrapper identity')
 need(dry['archive_only_changed_entries']==[17],'single target archive difference')
 for name,key in (('FCORE.bound.BIN','resident_bound_sha256'),('SRWFMOD.EXE','wrapper_sha256')):need(sha((DRY/name).read_bytes())==dry[key],'dry artifact '+name)
 need(sha((DRY/'BGM.BIN').read_bytes())=='db824687d893550325d283bcb780fc47b5caf6ac81dafd9f685204f975357897','dry archive identity')
 need(sha((BUILD/'FCORE.BIN').read_bytes())==b['resident_sha256']=='5ffdbd8f1c27ec8ae9fc4c252ed25fc74ea3b8973fb69a80930d27f6744e4dfa','linked core identity')
 need(sha((P/'generated-final/manifest.json').read_bytes())=='0b3fe3012d8e13970b5496622790fe4fb47142d51447b63035ce38e43c59e795','waveform manifest')
 # A model review is necessary but does NOT itself authorize a GUI or acceptance.
 for filename,digest in (('INDEPENDENT_LINK_REVIEW.md','0eca8f70c63d6ac2f46efa7e397858b6bb0eaafd6f02d6cac5baf051e9210cd7'),('INDEPENDENT_WAVEFORM_REVIEW.md','a95e5e611f8f6eba904d2044ccf9bc8ee8279a6f1f982f27323941e2620ec539'),('INDEPENDENT_DRY_REVIEW.md','a124ac63a32a945d7ba752b4f77d6d360942382e2804f87428d1ea055618f562')):
  need(sha((P/filename).read_bytes())==digest,'exact positive review identity '+filename)
 cache=PRIVATE/'reconstruction-v5/canonical-candidate-v3/cache';pairs=dict(zip(range(14,19),(7,8,9,14,61)))
 banks={r:((cache/f'record-{r}/staged.vh').read_bytes(),(cache/f'record-{r}/samples.adpcm').read_bytes())for r in pairs.values()}
 banks[14]=((BUILD/'staged.vh').read_bytes(),(BUILD/'samples.adpcm').read_bytes())
 need(sha(banks[14][0])==b['bank']['vh_sha256'] and sha(banks[14][1])==b['bank']['vb_sha256'] and len(banks[14][1])==242464,'reviewed bank')
 core=(BUILD/'FCORE.BIN').read_bytes();source=PRIVATE/'media-recovered';raw=(source/'disc.bin').read_bytes();cue=(source/'disc.cue').read_bytes()
 kwargs=dict(mapping_document=dry['mapping'],banks=banks,core_template=core,boot_spec=dry['boot_spec'])
 patches,report=disc.plan(raw,cue,**kwargs);need(disc.validate(raw,cue,patches,**kwargs)==report,'disc validation mismatch')
 for filename,h in (('BGM.BIN;1',sha((DRY/'BGM.BIN').read_bytes())),('FCORE.BIN;1',dry['resident_bound_sha256']),('SRWFMOD.EXE;1',dry['wrapper_sha256'])):need(report['files'][filename]['sha256']==h,'disc postimage '+filename)
 out.mkdir(parents=True,exist_ok=False);dest=out/'SRWF_record14_fixed1760_diagnostic.bin';h=hashlib.sha256()
 with dest.open('xb') as f:
  for lba in range(len(raw)//2352):f.write(patches.get(lba,raw[lba*2352:(lba+1)*2352]))
 with dest.open('rb') as f:
  for lba in range(len(raw)//2352):
   actual=f.read(2352);need(actual==patches.get(lba,raw[lba*2352:(lba+1)*2352]),'sector readback');h.update(actual)
  need(not f.read(1),'trailing media bytes')
 dest.with_suffix('.cue').write_text('FILE "'+dest.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n')
 report.update(generated_media_saved=True,saved_bytes_independently_reread=True,output_sha256=h.hexdigest(),output_bytes=dest.stat().st_size,
  candidate_identity=b['candidate_identity'],generator_manifest_sha256='0b3fe3012d8e13970b5496622790fe4fb47142d51447b63035ce38e43c59e795',
  builder_source_sha256=sha(Path(__file__).read_bytes()),gui_activated=False,baseline_files_modified=False,
  limitations=['Private temporary diagnostic, no approval of sound, SPU allocation, SE/reverb, lifetime or production.'])
 (out/'media-validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:report[k]for k in ('status','output_sha256','output_bytes','saved_bytes_independently_reread','gui_activated')},indent=2))
if __name__=='__main__':main()
