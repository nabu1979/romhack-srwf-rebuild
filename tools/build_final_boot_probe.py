#!/usr/bin/env python3
"""Build a Final bootstrap probe with optional audio adapters and boundary index."""
import argparse,hashlib,inspect,json,struct,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('workspace','exe','resident','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument("--hook-plan",type=Path)
    p.add_argument("--archive",type=Path)
    a=p.parse_args()
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    lp=a.workspace/'srwf-recovery/private/native-entry-reconstruction/loader';sys.path.insert(0,str(lp));import loader_index as loader
    if hashlib.sha256(Path(loader.__file__).read_bytes()).hexdigest()!='0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f':raise ValueError('loader source')
    loader.ORIGINAL_SHA='94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc';loader.TARGET_NAME='SLPS_019.24;1'
    s=inspect.getsource(loader._scalar_contract)
    for before,after in [('0x800530e4','0x80055998'),('0x135800','0x137800'),('0x800671b0','0x80069bd8'),('1<=len(out)<=40','1<=len(out)<=55')]:
        if s.count(before)!=1:raise ValueError('loader adaptation')
        s=s.replace(before,after)
    exec(compile(s,'<Final scalar contract>','exec'),loader.__dict__)
    elf=(a.resident/'resident.elf').read_bytes();report=json.loads((a.resident/'report.json').read_text())
    if hashlib.sha256(elf).hexdigest()!=report['elf_sha256']:raise ValueError('resident identity')
    off=struct.unpack_from('<I',elf,32)[0];ent,n=struct.unpack_from('<HH',elf,46)
    sections=[struct.unpack_from('<10I',elf,off+i*ent) for i in range(n)];sections=[x for x in sections if x[2]&2 and x[5]]
    end=max(x[3]+x[5] for x in sections)
    if not all(0x80200000<=x[3]<x[3]+x[5]<=0x80600000 for x in sections):raise ValueError('resident geometry')
    core=bytearray((end-0x80200000+2047)//2048*2048);code=[];zero=[]
    for x in sections:
        if x[1]==8:zero.append([x[3],x[3]+x[5]])
        else:core[x[3]-0x80200000:x[3]-0x80200000+x[5]]=elf[x[4]:x[4]+x[5]]
        if x[2]&4:code.append([x[3],x[3]+x[5]])
    symbols={x[2]:int(x[0],16) for l in subprocess.check_output(['nm',str(a.resident/'resident.elf')],text=True).splitlines() if len(x:=l.split())==3}
    index_args={}
    if a.archive:
        if not a.hook_plan:raise ValueError('custom archive requires audio hooks')
        from ps1_analysis_compare import extents
        archive=a.archive.read_bytes();table,ranges=extents(archive,'boundaries')
        if table!=320 or len(ranges)!=79:raise ValueError('Final archive geometry')
        loader.INDEX_DESTINATION=0x80114e20;loader.INDEX_BYTES=320
        def final_index(table,archive_size):
            if len(table)!=320:raise ValueError('Final boundary size')
            boundaries=[i*4+struct.unpack_from('<I',table,i*4)[0] for i in range(80)]
            if boundaries[0]!=320 or boundaries[-1]!=archive_size:raise ValueError('Final boundary endpoints')
            if any(x%4 or x>y for x,y in zip(boundaries,boundaries[1:])):raise ValueError('Final boundary order')
        loader._index_table=final_index
        index_args=dict(index_source=0x80200000+len(core),index_archive_size=len(archive))
        core.extend(archive[:320]);core.extend(bytes((-len(core))%2048))
    patches=[]
    if a.hook_plan:
        plan=json.loads(a.hook_plan.read_text())
        if plan['exe_sha256']!=loader.ORIGINAL_SHA or len(plan['hooks'])!=((41 if plan.get('final_clock') else 35)+(4 if plan.get('final_blocking_io') else 0)+(3 if plan.get('final_portrait') else 0)+(5 if plan.get('final_battle_skip') else 0)+(1 if plan.get('final_prologue') else 0)):raise ValueError('audio plan identity')
        if bool(plan.get('final_clock'))!=bool(report.get('final_clock')):raise ValueError('clock component and hook mismatch')
        if bool(plan.get('final_blocking_io'))!=bool(report.get('final_blocking_io')):raise ValueError('blocking IO component and hook mismatch')
        if bool(plan.get('final_portrait'))!=bool(report.get('final_portrait')):raise ValueError('portrait component and hook mismatch')
        if bool(plan.get('final_battle_skip'))!=bool(report.get('final_battle_skip')):raise ValueError('battle skip component and hook mismatch')
        if bool(plan.get('final_prologue'))!=bool(report.get('final_prologue')):raise ValueError('prologue component and hook mismatch')
        for row in plan['hooks']:
            kind=row['kind'];target=symbols.get(row['symbol'])
            if kind=='zero':replacement=0
            else:
                if kind not in ('call','jump','pointer') or target is None or not any(lo<=target<hi for lo,hi in code):raise ValueError('audio hook target')
                replacement=target if kind=='pointer' else (0x0c000000 if kind=='call' else 0x08000000)|((target>>2)&0x3ffffff)
            patches.append([row['address'],row['preimage'],replacement])
    c=loader.make_contract(a.exe.read_bytes(),bytes(core),patches,init_entry=symbols['srwf_psf_init'],code_ranges=code,zero_ranges=zero,archive_policy='repacked-stop' if a.archive else 'preserved-native',**index_args)
    g=loader.generate(c,target_name=loader.TARGET_NAME)
    if g['code_data_bytes']>4096:raise ValueError('wrapper overflow')
    a.out.mkdir(parents=True);(a.out/'FCORE.BIN').write_bytes(core);(a.out/'SRWFMOD.EXE').write_bytes(g['exe'])
    (a.out/'build.json').write_text(json.dumps(dict(contract=c,wrapper_code_data_bytes=g['code_data_bytes'],wrapper_sha256=hashlib.sha256(g['exe']).hexdigest(),core_sha256=hashlib.sha256(core).hexdigest(),symbols=symbols,audio_adapter_hooks_enabled=bool(patches),custom_bgm_assets_enabled=bool(a.archive),archive_sha256=hashlib.sha256(archive).hexdigest() if a.archive else None),indent=2)+'\n')
if __name__=='__main__':main()
