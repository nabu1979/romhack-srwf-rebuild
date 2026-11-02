#!/usr/bin/env python3
"""Rebind the F-only resident to MUSIC57, preserving every BGM/media asset."""
import argparse
import hashlib
import inspect
import json
import mmap
import struct
import sys
from pathlib import Path
from f_resident_binding import call_gates

BASE_RAW='7185a5bdc5df1a1dcd19b908e7485d5489d57e57a4c88f5e254ffcf568c0a894'
BASE_CORE='b6618c06fc6f4be1b94e8aee7a8b98a36bc15b9ac7d07eb56e810753caf61749'
NEW_CORE='0ebece0170fbfb2b4711d3f4c0ba387bb6835ea4abb4f3068bd9aff091400b83'

def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','baseline','music-build','skip','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();private=a.workspace.resolve()/'srwf-recovery/private'
    need('private' in a.out.parts and not a.out.exists(),'fresh private output')
    sys.path[:0]=[str(private/'native-entry-reconstruction/loader'),str(private/'native-entry-reconstruction/compact31')]
    import loader_index as loader
    import disc_layout_compact as disc
    need(sha(Path(loader.__file__).read_bytes())=='0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f','loader identity')
    source=inspect.getsource(loader._scalar_contract)
    need(source.count('1<=len(out)<=40')==1,'loader hook boundary')
    exec(compile(source.replace('1<=len(out)<=40','1<=len(out)<=58'),'<58-hooks>','exec'),loader.__dict__)
    old=json.loads((a.baseline/'build.json').read_text())
    oldcore=(a.baseline/'FCORE.bound.BIN').read_bytes()
    need(sha(oldcore)==BASE_CORE and old['combined_core_sha256']==BASE_CORE,'MUSIC57 core identity')
    music=json.loads((a.music_build/'build.json').read_text())
    plan=json.loads((a.music_build/'hook-plan.json').read_text())
    core=bytearray((a.music_build/'FCORE.BIN').read_bytes())
    need(sha(core)==NEW_CORE==music['resident_sha256']==plan['resident_sha256'],'F-only core identity')
    stage=json.loads((a.music_build/'stage1-build.json').read_text())
    need(stage.get('f_v2_only',{}).get('integrity_checks_retained'),'F-only generator report')
    skip=json.loads((a.skip/'build.json').read_text());image=(a.skip/'skip.bin').read_bytes()
    need(sha(image)==skip['sha256'],'skip image identity')
    for flag in ('display','display_packets','portrait_reuse','song_clock','main_yield','fastmem','prologue','fixed_gp_verified'):
        need(skip[flag] and old['skip'][flag],'preserve enabled feature: '+flag)
    need(not skip['fresh_ticks'] and not skip['pause_before_commit'],'preserve clock policy')
    need(skip['base']==old['skip']['base']==0x805c0000 and skip['symbols']==old['skip']['symbols'],'unchanged skip layout')
    need(skip['bgm_binding']==dict(core_sha256=NEW_CORE,status=music['symbols']['status'],main_ticks=music['symbols']['srwf_main_ticks']),'BGM state binding')
    gates=call_gates(a.music_build,music,core)
    expected=[(at,before,0x0c000000|((skip['symbols'][name]>>2)&0x3ffffff)) for at,before,name in gates]
    need([tuple(x) for x in skip['resident_patches']]==expected,'symbol-resolved internal calls')
    for at,before,after in expected:
        need(struct.unpack_from('<I',core,at-0x80200000)[0]==before,'resident call preimage')
        struct.pack_into('<I',core,at-0x80200000,after)
    # Same 57-item menu, even though the build template includes unused cues.
    table=music['symbols']['srwf_soundselect_table']-0x80200000
    oldtable=old['soundselect']['table_address']-0x80200000
    need(core[table:table+106]==oldcore[oldtable:oldtable+106],'original53 menu identity')
    need(core[table+106:table+122]==bytes([37,240,48,241,66,242,67,243,68,244,61,245,78,246,255,255]),'source menu tail')
    core[table:table+122]=oldcore[oldtable:oldtable+122]
    index=plan['index_source']-0x80200000
    oldindex=old['contract']['index_block']['source']-0x80200000
    need(core[index:index+640]==bytes(640),'new index reservation')
    core[index:index+640]=oldcore[oldindex:oldindex+640]
    offset=skip['base']-0x80200000
    need(len(core)<=offset and all(hi<=skip['base'] for lo,hi in music['zero_ranges']),'component separation')
    core+=bytes(offset-len(core))+image;core+=bytes((-len(core))%2048)
    need(len(core)==len(oldcore),'unchanged ISO extent')
    patches=[(r['address'],r['preimage'],r['replacement']) for r in plan['scalar_patches']]
    need(len(patches)==42,'music hook count')
    # Skip layout and behavior are unchanged. Native hook sets must match the
    # accepted build exactly; only the 42 BGM entry addresses are regenerated.
    patches += [(0x80000000+at,before,skip['symbols'][name]) for at,before,name in skip['patches']]
    for key in ('portrait_patches','wait_patches','memory_patches','prologue_patches'):
        need(skip[key]==old['skip'][key],'unchanged native skip hooks: '+key)
        patches += [tuple(row) for row in skip[key]]
    exe=(private/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes()
    need(sha(exe)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','original executable')
    block=old['contract']['index_block']
    contract=loader.make_contract(exe,bytes(core),patches,init_entry=plan['init_entry'],code_ranges=music['code_ranges']+skip['code_ranges'],zero_ranges=music['zero_ranges']+skip['zero_ranges'],index_source=plan['index_source'],index_archive_size=block['new_archive_size'],archive_policy='repacked-stop')
    generated=loader.generate(contract);wrapper=generated['exe']
    need(len(contract['patches'])==58 and generated['code_data_bytes']<=4096,'loader bounds')
    changes={}
    with (a.baseline/'SRWF_F_SKIP_DIAGNOSTIC.bin').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        need(sha(raw)==BASE_RAW,'MUSIC57 disc identity')
        root=disc.xa.validate_sector(raw[22*2352:23*2352],22);rows,_=disc.records(root);by={n:r for _,r,n in rows}
        for name,payload in ((disc.CORE,core),(disc.WRAPPER,wrapper)):
            record=by[name];lba,size=disc.both(record,2),disc.both(record,10)
            need(size==len(payload),'unchanged file extent')
            if name==disc.CORE:need(disc._read(raw,lba,size)==oldcore,'ISO core preimage')
            for n in range(disc.sectors(size)):
                at=lba+n;sector=disc._expected_sector(raw,at,payload[n*2048:(n+1)*2048].ljust(2048,b'\0'),n==disc.sectors(size)-1)
                if sector!=raw[at*2352:(at+1)*2352]:changes[at]=sector
        # Every BGM and every other asset sector is copied unchanged.
        ar=by[b'BGM.BIN;1'];al,az=disc.both(ar,2),disc.both(ar,10)
        need(not any(al<=n<al+disc.sectors(az) for n in changes),'no BGM sector changes')
        archive_sha=sha(disc._read(raw,al,az))
        for lba,sector in changes.items():disc.xa.validate_sector(sector,lba)
        a.out.mkdir(parents=True);(a.out/'FCORE.bound.BIN').write_bytes(core);(a.out/'SRWFMOD.EXE').write_bytes(wrapper)
        path=a.out/'SRWF_F_SKIP_DIAGNOSTIC.bin';digest=hashlib.sha256()
        with path.open('xb') as dest:
            for lba in range(len(raw)//2352):
                sector=changes.get(lba,raw[lba*2352:(lba+1)*2352]);dest.write(sector);digest.update(sector)
        with path.open('rb') as check:
            for lba in range(len(raw)//2352):need(check.read(2352)==changes.get(lba,raw[lba*2352:(lba+1)*2352]),'complete readback')
            need(not check.read(1),'no trailing bytes')
        (a.out/'SRWF_F_SKIP_DIAGNOSTIC.cue').write_bytes((a.baseline/'SRWF_F_SKIP_DIAGNOSTIC.cue').read_bytes())
    report=dict(schema='srwf-f-v2-only-media-v1',baseline_raw_sha256=BASE_RAW,baseline_core_sha256=BASE_CORE,music_core_sha256=NEW_CORE,
        combined_core_sha256=sha(core),combined_core_bytes=len(core),wrapper_sha256=sha(wrapper),wrapper_code_data_bytes=generated['code_data_bytes'],
        image_sha256=digest.hexdigest(),bgm_archive_sha256=archive_sha,all_media_assets_unchanged=True,
        contract=contract,patch_count=len(contract['patches']),skip=skip,resident_patches=expected,changed_sectors=sorted(changes),
        soundselect=dict(old['soundselect'],table_address=table+0x80200000),title_asset=old['title_asset'],
        limits=['Cold boot validation still required.','No speedup or reduction of observed failures established by static build.'])
    (a.out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k.endswith('sha256') or k=='all_media_assets_unchanged'},indent=2))

if __name__=='__main__':main()
