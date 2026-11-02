#!/usr/bin/env python3
"""Add verified SS title PCM through the existing native PS one-shot path."""
import argparse, hashlib, importlib.util, json, mmap, struct, sys
from pathlib import Path

def sha(data): return hashlib.sha256(data).hexdigest()
def need(value, message):
    if not value: raise ValueError(message)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','baseline','music-build','asset','out'): p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(); private=a.workspace.resolve()/'srwf-recovery/private'; base=a.baseline.resolve(); out=a.out.resolve()
    need('private' in out.parts and not out.exists(),'fresh private output required')
    sys.path[:0]=[str(private/'native-entry-reconstruction/loader'),str(private/'native-entry-reconstruction/compact31')]
    import loader_index as loader
    import disc_layout_compact as disc
    need(sha(Path(loader.__file__).read_bytes())=='0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f','loader identity')
    source=__import__('inspect').getsource(loader._scalar_contract)
    need(source.count('1<=len(out)<=40')==1,'loader hook boundary')
    exec(compile(source.replace('1<=len(out)<=40','1<=len(out)<=58'),'<skip-58-hooks>','exec'),loader.__dict__)
    old=json.loads((base/'build.json').read_text()); oldcore=(base/'FCORE.bound.BIN').read_bytes()
    need(sha(oldcore)=='3630a515c6f1745263a00c1b640bccca01c0c0568182e9721bfaa0f621ab1ce2','MUSIC56 core identity')
    music=json.loads(a.music_build.read_text()); address=music['symbols']['srwf_soundselect_table']
    need(address==0x8021c014,'table symbol identity')
    i=address-0x80200000; before=oldcore[i:i+122]
    exe=(private/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes()
    need(sha(exe)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','original executable identity')
    original=exe[0x12ca74-0x10000+0x800:][:106]
    tail=bytes([37,240,48,241,66,242,67,243,68,244,61,245,78,246,255,255])
    need(before==original+bytes([37,240,48,241,61,245,255,255])+tail[8:],'exact MUSIC56_TRIAL02 menu')
    # Original53 + three converted additions + the newly converted PCM cue.
    after=original+bytes([37,240,48,241,61,245,78,246,255,255])+tail[10:]
    need(len(after)==122 and len(after[106:].split(bytes([255,255]))[0])==8,'57-item table geometry')
    core=oldcore[:i]+after+oldcore[i+122:]
    changed=[j for j,(x,y) in enumerate(zip(oldcore,core)) if x!=y]
    need(changed and all(i+112<=j<i+116 for j in changed),'only selectable table entries changed')
    contract0=old['contract'];block=contract0['index_block']
    contract=loader.make_contract(exe,core,[tuple(x) for x in contract0['patches'] if x[0]!=0x800671b0],init_entry=contract0['init_entry'],code_ranges=contract0['code_ranges'],zero_ranges=contract0['zero_ranges'],index_source=block['source'],index_archive_size=block['new_archive_size'],archive_policy='repacked-stop')
    generated=loader.generate(contract);wrapper=generated['exe'];need(generated['code_data_bytes']<=4096,'wrapper capacity')
    patchmap={}
    with (base/'SRWF_F_SKIP_DIAGNOSTIC.bin').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        need(sha(raw)=='a0afce3412a6d69f07d91cc50e514f47398d208291fc4090a1a4173b5cd3ed6e','MUSIC56 raw identity')
        root=disc.xa.validate_sector(raw[22*2352:23*2352],22); rows,_=disc.records(root); by={n:r for _,r,n in rows}
        cr,wr=by[disc.CORE],by[disc.WRAPPER];clba,wlba=disc.both(cr,2),disc.both(wr,2)
        need(disc._read(raw,clba,disc.both(cr,10))==oldcore,'baseline ISO core')
        need(len(core)==disc.both(cr,10) and len(wrapper)==disc.both(wr,10),'unchanged file extents')
        for lo,payload in ((clba,core),(wlba,wrapper)):
            for n in range(disc.sectors(len(payload))):
                lba=lo+n;sector=disc._expected_sector(raw,lba,payload[n*2048:(n+1)*2048].ljust(2048,b'\0'),n==disc.sectors(len(payload))-1)
                if sector!=raw[lba*2352:(lba+1)*2352]:patchmap[lba]=sector
        from ps1_analysis_compare import extents
        ar=by[b'BGM.BIN;1']; al,az=disc.both(ar,2),disc.both(ar,10)
        archive=bytearray(disc._read(raw,al,az)); _,ranges=extents(archive,'paired'); start,end=ranges[68]
        asset=json.loads((a.asset/'asset.json').read_text()); replacement=(a.asset/'archive68.bin').read_bytes()
        need(asset['source']['cue']=='0x7f00' and asset['source']['xa_sha256']=='2b3f0d1ecdf2685fa7868a8cea8258f16da8d82a00b80ecc6a2096206189475e','verified SS PCM source')
        need(sha(archive[start:end])==asset['target']['original_archive_sha256'],'unchanged native archive68 preimage')
        need(len(replacement)==end-start and sha(replacement)==asset['target']['archive_sha256'],'same extent replacement')
        archive[start:end]=replacement
        # No archive relocation, index or loader hook changes.
        for n in range(start//2048,(end+2047)//2048):
            lba=al+n; sector=disc._expected_sector(raw,lba,archive[n*2048:(n+1)*2048].ljust(2048,b'\0'),n==disc.sectors(az)-1)
            if sector!=raw[lba*2352:(lba+1)*2352]: patchmap[lba]=sector
        for lba,sector in patchmap.items():disc.xa.validate_sector(sector,lba)
        out.mkdir(parents=True); (out/'FCORE.bound.BIN').write_bytes(core);(out/'SRWFMOD.EXE').write_bytes(wrapper)
        image=out/'SRWF_F_SKIP_DIAGNOSTIC.bin'; digest=hashlib.sha256()
        with image.open('xb') as dest:
            for lba in range(len(raw)//2352):
                sector=patchmap.get(lba,raw[lba*2352:(lba+1)*2352]);dest.write(sector);digest.update(sector)
        with image.open('rb') as check:
            for lba in range(len(raw)//2352):need(check.read(2352)==patchmap.get(lba,raw[lba*2352:(lba+1)*2352]),'complete image readback')
        cue=(base/'SRWF_F_SKIP_DIAGNOSTIC.cue').read_bytes();(out/'SRWF_F_SKIP_DIAGNOSTIC.cue').write_bytes(cue)
    report=dict(old);report.update(schema='srwf-music57-title-pcm-v1',baseline_raw_sha256=old['image_sha256'],baseline_core_sha256=old['combined_core_sha256'],combined_core_sha256=sha(core),wrapper_sha256=sha(wrapper),wrapper_code_data_bytes=generated['code_data_bytes'],image_sha256=digest.hexdigest(),contract=contract,changed_sectors=sorted(patchmap),title_asset=asset,soundselect=dict(count=57,added_cues=[37,48,61,78],removed_cues=[66,67,68],table_address=address,changed_byte_offsets=changed),limits=['SS PCM title cue added through one native voice; 56 custom routes and their code unchanged.', 'Cold boot and interactive SoundSelect testing required.'])
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ('combined_core_sha256','wrapper_sha256','image_sha256','soundselect')}))

if __name__=='__main__':main()
