#!/usr/bin/env python3
"""Append the checked skip component to REDESIGN05; private diagnostic media only."""
import argparse, hashlib, inspect, json, mmap, struct, sys
from pathlib import Path
BASE_RAW_SHA='3978da6304863c3a91ee9ab00ca6fe8147e4a77d2da5624bf89f99ac849d982d'
BASE_CORE_SHA='56a8134f27bbb2c5bae6e7ded02ef0e087824d7d1989f97fb94753e8fb177467'
LOADER_SHA='0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f'
def need(x,why):
    if not x:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    need(__debug__,'inherited media checks require normal Python')
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('workspace','skip','out'):ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--bgm-media',type=Path,help='reviewed stage23/24 media with extra cues')
    ap.add_argument('--write-media',action='store_true',help='otherwise write only the small candidate package and verification report')
    a=ap.parse_args();root=a.workspace.resolve();out=a.out.resolve();need('private' in out.parts and not out.exists(),'fresh private output')
    private=root/'srwf-recovery/private';baseline=private/'rebuild-stage22-media01'
    raw_sha,core_sha=BASE_RAW_SHA,BASE_CORE_SHA
    skip_base=0x80584000
    if a.bgm_media:
        baseline=a.bgm_media.resolve()
        need(baseline.is_relative_to(private),'private reviewed BGM media')
        variants = {
            'rebuild-stage23-media01': ('da5061cc675f84051b4c572de4ec7e0b0cd5431caa007cdedbe146409e4fb378', 'c1f2aa4c610188c885bf80efa432271fe214b8851cdf242935fb143fb7104701', '1ba616e5da8040c678c68a17fc86ed40d58f9f00bb116cd87f76d00144e90598', 0x8057bb60, 0x8057ef80, 0x80584000),
            'rebuild-stage24-media01': ('4a01c574e67325167553edff3767c33dcb73ec90fef8620cbad819c67a4c0bcf', '02ff8d27fcd124d931fa210d8395879e3a1da68eb0bea5703c06b8bb5ad1ac3a', 'd1b3807ddc5eece80d33561699f47e957c846ab0efb9af887061945f009fab48', 0x8057c6f0, 0x8057fb10, 0x805c0000),
        }
        need(baseline.name in variants, 'reviewed extra-cue media variant')
        raw_sha,core_sha,bgm_sha,bgm_status,bgm_ticks,skip_base=variants[baseline.name]
    sys.path[:0]=[str(private/'native-entry-reconstruction/loader'),str(private/'native-entry-reconstruction/compact31')]
    import loader_index as loader
    import disc_layout_compact as disc
    need(sha(Path(loader.__file__).read_bytes())==LOADER_SHA,'original loader source')
    source=inspect.getsource(loader._scalar_contract);need(source.count('1<=len(out)<=40')==1,'loader hook boundary')
    exec(compile(source.replace('1<=len(out)<=40','1<=len(out)<=58'),'<skip-58-hooks>', 'exec'),loader.__dict__)
    old=json.loads((baseline/'media-preparation.json').read_text())['contract']
    oldcore=(baseline/'FCORE.bound.BIN').read_bytes();need(sha(oldcore)==core_sha and old['aux_sha256']==core_sha,'reviewed BGM core')
    build=json.loads((a.skip/'build.json').read_text());image=(a.skip/'skip.bin').read_bytes()
    if a.bgm_media:
        need(build.get('bgm_binding')==dict(core_sha256=bgm_sha,status=bgm_status,main_ticks=bgm_ticks),'moved BGM state binding')
    else:need(not build.get('bgm_binding'),'stage22 requires default BGM binding')
    need(build['base']==skip_base and build['display'] and not build['pause_before_commit'] and build['fixed_gp_verified'],'integrated display build')
    need(sha(image)==build['sha256'],'skip image identity')
    offset=build['base']-0x80200000;need(len(oldcore)<=offset,'append outside the entire accepted BGM image')
    need(all(end<=build['base'] for _,end in old['zero_ranges']),'BGM BSS outside skip ownership')
    core=bytearray(oldcore+bytes(offset-len(oldcore))+image);core+=bytes((-len(core))%2048)
    resident_patches=build.get('resident_patches',[])
    expected=[(0x80211d18,0x0c0841d1,'f_card_music_step')]
    if build.get('fresh_ticks'):expected.append((0x80211bdc,0x0c086ee4,'f_fresh_tick_take'))
    need(not (build.get('fresh_ticks') and build.get('song_clock')),'one clock policy')
    if build.get('song_clock'):
        expected += [(0x80211bdc,0x0c086ee4,'f_song_tick_take'),(0x802111d4,0x0c083fe4,'f_song_set_bound')]
    need(len(resident_patches)==len(expected),'declared resident call gates')
    for (address,before,after),(wanted,original,symbol) in zip(resident_patches,expected):
        need(address==wanted and before==original and after==(0x0c000000|((build['symbols'][symbol]>>2)&0x03ffffff)),'resident gate identity')
        gate_offset=address-0x80200000
        need(struct.unpack_from('<I',core,gate_offset)[0]==before,'accepted resident call preimage')
        struct.pack_into('<I',core,gate_offset,after)
    restored=bytearray(core[:len(oldcore)])
    for address,before,_ in resident_patches:struct.pack_into('<I',restored,address-0x80200000,before)
    need(restored==oldcore and len(core)<=0x400000,'only declared BGM calls changed and loader capacity')
    core=bytes(core)
    target=(private/'reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27').read_bytes()
    patches=[tuple(p) for p in old['patches'] if p[0]!=0x800671b0]
    need(len(patches)==42 and len(build['patches'])==5,'known hook sets')
    patches += [(0x80000000+p,b,build['symbols'][name]) for p,b,name in build['patches']]
    portrait_patches=build.get('portrait_patches',[])
    expected_portrait=[]
    if build.get('portrait_reuse'):
        expected_portrait=[(0x80073150,0x27bdffc8,0x08000000|((build['symbols']['f_portrait_request']>>2)&0x03ffffff)),
                           (0x80073154,0xafb00018,0),
                           (0x80127ffc,0x8006a090,build['symbols']['f_portrait_finish'])]
    need([tuple(p) for p in portrait_patches]==expected_portrait,'portrait hook contract')
    patches += expected_portrait
    expected_wait=[]
    if build.get('main_yield'):
        need(build.get('song_clock') and not build.get('fresh_ticks'),'wait service requires song clock')
        expected_wait=[(0x8010291c,0x3c028013,0x08000000|((build['symbols']['f_main_wait']>>2)&0x03ffffff)),
                       (0x80102920,0x8c42da6c,0)]
    need([tuple(p) for p in build.get('wait_patches',[])]==expected_wait,'wait hook contract')
    patches += expected_wait
    expected_memory=[]
    if build.get('fastmem'):
        for address,name in ((0x8010ec1c,'f_memcpy'),(0x8010ec2c,'f_memset')):
            expected_memory += [(address,0x240a00a0,0x08000000|((build['symbols'][name]>>2)&0x03ffffff)),(address+4,0x01400008,0)]
    need([tuple(p) for p in build.get('memory_patches',[])]==expected_memory,'memory veneer hook contract')
    patches += expected_memory
    expected_prologue=[]
    if build.get('prologue'):
        expected_prologue=[(0x800f0054,0x0c03c2f4,0x0c000000|((build['symbols']['f_prologue_update']>>2)&0x03ffffff))]
    need([tuple(p) for p in build.get('prologue_patches',[])]==expected_prologue,'prologue update hook contract')
    patches += expected_prologue
    code=old['code_ranges']+build['code_ranges'];zero=old['zero_ranges']+build['zero_ranges']
    contract=loader.make_contract(target,core,patches,init_entry=old['init_entry'],code_ranges=code,zero_ranges=zero,index_source=old['index_block']['source'],index_archive_size=old['index_block']['new_archive_size'],archive_policy='repacked-stop')
    generated=loader.generate(contract);wrapper=generated['exe'];need(generated['code_data_bytes']<=4096,'wrapper capacity')
    patchmap={}
    with (baseline/'SRWF_F_DIAGNOSTIC.bin').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as raw:
        need(sha(raw)==raw_sha,'exact reviewed BGM media')
        root_sector=disc.xa.validate_sector(raw[22*2352:23*2352],22);rows,_=disc.records(root_sector);by={n:(p,r) for p,r,n in rows}
        corepos,cr=by[disc.CORE];_,wr=by[disc.WRAPPER];core_lba=disc.both(cr,2);wrapper_lba=disc.both(wr,2)
        need(disc._read(raw,core_lba,disc.both(cr,10))==oldcore,'baseline ISO/core binding')
        need(core_lba+disc.sectors(len(core))<=1330+disc.sectors(13831376),'old BGM reserved extent')
        need(disc.sectors(len(wrapper))==disc.sectors(disc.both(wr,10)) and len(wrapper)==disc.both(wr,10),'unchanged wrapper directory extent')
        for _,r,n in rows:
            if n in (disc.CORE,b'\0',b'\1'):continue
            lo=disc.both(r,2);hi=lo+disc.sectors(disc.both(r,10))
            need(core_lba+disc.sectors(len(core))<=lo or hi<=core_lba,'no other ISO owner overlap')
        newroot=bytearray(root_sector);newroot[corepos+10:corepos+18]=disc.bi(len(core))
        patchmap[22]=disc._expected_sector(raw,22,bytes(newroot),False,True)
        for lo,payload in ((core_lba,core),(wrapper_lba,wrapper)):
            for i in range(disc.sectors(len(payload))):
                lba=lo+i;sector=disc._expected_sector(raw,lba,payload[2048*i:2048*(i+1)].ljust(2048,b'\0'),i==disc.sectors(len(payload))-1)
                if sector!=raw[2352*lba:2352*(lba+1)]:patchmap[lba]=sector
        for lba,sector in patchmap.items():disc.xa.validate_sector(sector,lba)
        out.mkdir(parents=True)
        for name,data in [('FCORE.bound.BIN',core),('SRWFMOD.EXE',wrapper)]:
            with (out/name).open('xb') as dest:dest.write(data)
        image_sha=None
        if a.write_media:
            image_path=out/'SRWF_F_SKIP_DIAGNOSTIC.bin';digest=hashlib.sha256()
            with image_path.open('xb') as dest:
                for lba in range(len(raw)//2352):
                    sector=patchmap.get(lba,raw[lba*2352:(lba+1)*2352]);dest.write(sector);digest.update(sector)
            image_sha=digest.hexdigest()
            with image_path.open('rb') as check:
                for lba in range(len(raw)//2352):need(check.read(2352)==patchmap.get(lba,raw[lba*2352:(lba+1)*2352]),'complete media readback')
                need(not check.read(1),'media extent')
            cue=(baseline/'SRWF_F_DIAGNOSTIC.cue').read_bytes();oldname=disc.cue_geometry(cue)['file'].encode();need(cue.count(oldname)==1,'CUE filename')
            (out/'SRWF_F_SKIP_DIAGNOSTIC.cue').write_bytes(cue.replace(oldname,image_path.name.encode()))
    report=dict(schema='srwf-skip-private-media-v1',baseline_raw_sha256=raw_sha,baseline_core_sha256=core_sha,baseline_prefix_bytes=len(oldcore),baseline_prefix_unchanged=False,baseline_prefix_patch_bytes=4*len(resident_patches),resident_patches=resident_patches,skip=build,combined_core_sha256=sha(core),combined_core_bytes=len(core),wrapper_sha256=sha(wrapper),wrapper_code_data_bytes=generated['code_data_bytes'],patch_count=len(contract['patches']),changed_sectors=sorted(patchmap),image_sha256=image_sha,contract=contract,limits=['Private diagnostic, not a distributed release.','Cold boot and in-game behavior must be checked independently.','Supported result categories are defined by the recorded source; unclassified outcomes retain original animation.','Old emulator states replace resident RAM and hooks; loading one does not exercise this media build.'])
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['combined_core_sha256','combined_core_bytes','wrapper_code_data_bytes','patch_count','image_sha256']}))
if __name__=='__main__':main()
