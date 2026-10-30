"""Root-authorized LOCAL disposable scout media. Never edits inputs/publishes.

Hard-gated to independently reviewed generated code + green exact test reports.
No emulator launch. Authored source manifest excludes the emitted private media.
"""
from pathlib import Path
import argparse, hashlib, json, sys
from build_scout import inputs, DEFAULT_BUILD, sha
from scout_codegen import ROOT

P=Path(__file__).resolve().parent
WORK=P.parents[1];PRIVATE=WORK.parent
sys.path.insert(0,str(PRIVATE/'astra-common-converter/all65-package'))
sys.path.insert(0,str(PRIVATE/'native-entry-reconstruction/loader'))
sys.path.insert(0,str(PRIVATE/'native-entry-reconstruction/compact31'))
import disc_layout_compact as disc

APPROVED_SCOUT='e358e891c766f218a1acc8721e3b7da88e25af1d243e28437fcc300896b88c9d'
APPROVED_COMPOSITION='09e4a27682724e47b7080ab6204904710b3876e72d88cf494ae10dd79c36a29b'
APPROVED_CODEGEN='4d06e8baaf49ffbaa34a0086ba85613bf14124b9843b69682bf44f4417b03d5c'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    tests=json.loads((P/'test-report.json').read_text());composition=json.loads((P/'composition-report.json').read_text())
    assert tests['status']=='PASS_SYNTHETIC_GENERATED_MIPS_ORIGINAL_NATIVE'and tests['unittest_groups']==23
    assert composition['status']=='PASS_DRY_EXACT_COMPOSED_LOADER_INSTRUCTION_MODEL'
    for name,h in tests['source_sha256'].items():assert sha((P/name).read_bytes())==h
    assert sha((P/'scout_codegen.py').read_bytes())==APPROVED_CODEGEN
    original,template,meta,blob,a,hooks,m=inputs()
    assert sha(blob)==APPROVED_SCOUT==tests['generated_code_sha256']==composition['scout_sha256']
    report=json.loads((DEFAULT_BUILD/'media-preparation.json').read_text());boot=report['boot_spec']
    core=template+blob+bytes(m['end']-m['base']-len(blob))
    newboot=dict(patches=boot['patches']+m['patches'],init_entry=boot['init_entry'],
        code_ranges=boot['code_ranges']+[[m['base'],m['base']+len(blob)]],
        zero_ranges=boot['zero_ranges']+[[m['state'],m['end']]],index_source=boot['index_source'])
    cache=PRIVATE/'reconstruction-v5/canonical-candidate-v3/cache'
    pairs=dict(zip(range(14,19),(7,8,9,14,61)))
    banks={r:((cache/f'record-{r}/staged.vh').read_bytes(),(cache/f'record-{r}/samples.adpcm').read_bytes())for r in pairs.values()}
    source=PRIVATE/'media-recovered';raw=(source/'disc.bin').read_bytes();cue=(source/'disc.cue').read_bytes()
    kwargs=dict(mapping_document=report['mapping'],banks=banks,core_template=core,boot_spec=newboot)
    patches,r=disc.plan(raw,cue,**kwargs)
    assert disc.validate(raw,cue,patches,**kwargs)==r
    assert r['files']['FCORE.BIN;1']['sha256']==APPROVED_COMPOSITION==composition['resident_sha256']
    assert r['files']['SRWFMOD.EXE;1']['sha256']==composition['wrapper_sha256']
    assert r['files']['BGM.BIN;1']['sha256']==sha((DEFAULT_BUILD/'BGM.BIN').read_bytes())
    args.out.mkdir(parents=True,exist_ok=False)
    dest=args.out/'SRWF_clock_scout_v2.bin'
    with dest.open('xb')as f:
        for lba in range(len(raw)//2352):f.write(patches.get(lba,raw[lba*2352:(lba+1)*2352]))
    h=hashlib.sha256()
    with dest.open('rb')as f:
        for lba in range(len(raw)//2352):
            actual=f.read(2352);assert actual==patches.get(lba,raw[lba*2352:(lba+1)*2352]);h.update(actual)
        assert not f.read(1)
    dest.with_suffix('.cue').write_text('FILE "'+dest.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n')
    # Only private local metadata. No original raw bytes enter source manifest.
    r.update(generated_media_saved=True,saved_bytes_independently_reread=True,
        output_sha256=h.hexdigest(),output_bytes=dest.stat().st_size,output_path=str(dest.resolve()),
        reviewed_scout_sha256=APPROVED_SCOUT,reviewed_composition_sha256=APPROVED_COMPOSITION,
        state_address=m['state'],service_budget=65536,gui_activated=False,
        unchanged_family_archive=True,baseline_files_modified=False,
        builder_source_sha256=sha((P/'prepare_scout_media.py').read_bytes()))
    (args.out/'media-validation.json').write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in('status','output_path','output_sha256','output_bytes','state_address','gui_activated')},indent=2))

if __name__=='__main__':main()
