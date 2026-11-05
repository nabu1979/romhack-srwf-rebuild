#!/usr/bin/env python3
"""Compile/link a private Final resident probe from authenticated F sources.
No native hooks installed; optional authenticated Final assets and adapters.
"""
import argparse,hashlib,json,os,re,subprocess,sys,struct
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('workspace','baseline','bindings','zig','out','exe'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument("--clock",action="store_true",help="Final song clock, card-info gate, VSync service and fast memory")
    p.add_argument("--assets",type=Path,help="validated private Final descriptor overlay")
    p.add_argument("--blocking-io",action="store_true",help="Final movie/card suspension; requires --clock")
    p.add_argument("--portrait",action="store_true",help="Final dialogue portrait reuse guard; requires --clock")
    p.add_argument("--battle-skip",type=Path,help="authenticated private Final display component and assets")
    p.add_argument("--prologue",action="store_true",help="Final R1 local prologue fast forward")
    a=p.parse_args()
    if (a.blocking_io or a.portrait or a.battle_skip or a.prologue) and not a.clock:raise ValueError("blocking IO requires clock")
    meta=json.loads((a.baseline/'build.json').read_text());binding=json.loads(a.bindings.read_text())
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    exe=a.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest()!='94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc':raise ValueError('Final executable identity')
    for address,words in [(0x80056bbc,(0x27bdffe8,0x3c028015)),(0x800ff9d4,(0x3c018015,0xac203b84)),(0x801042e4,(0x03e00008,0x316200ff)),(0x80103d94,(0x02401021,0x8fbf0144))]:
        if struct.unpack_from('<2I',exe,address-0x80010000+0x800)!=words:raise ValueError('displaced native words')
    if a.clock:
        for address,words in [(0x80107740,(0x3c028013,0x8c42ff6c)),(0x80113a40,(0x240a00a0,0x01400008,0x2409002a)),(0x80113a50,(0x240a00a0,0x01400008,0x2409002b))]:
            if struct.unpack_from('<'+'I'*len(words),exe,address-0x80010000+0x800)!=words:raise ValueError('Final clock/memory native preimage')
    repo=Path(__file__).resolve().parents[1]
    private=a.workspace/'srwf-recovery/private';family=private/'family-pack-work/rr0/resident-diagnostic'
    sys.path.insert(0,str(private/'reconstruction-v5'));from build_mips import FLAGS,suite
    includes=[a.baseline/'src',family/'native-switch-04/final/src',family/'stop-failure-02/quiet-fix/src',family/'stop-failure-02/quiet-fix/generation-guard',family/'src',family/'run-domain',family/'generation-guard',family/'converter/generated',private/'native-entry-reconstruction/src',*suite.INCLUDES]
    overlay={}
    if a.assets:
        am=json.loads((a.assets/'report.json').read_text())
        if am['total_records'] not in (61,62) or am['added_records']!=[28,29,30,31,59]+([62] if am['total_records']==62 else []) or not am['prepared_validated']:raise ValueError('Final descriptor overlay')
        if am['total_records']==62 and am.get('effect62_policy')!='live_bus4_binary_native_eon_diagnostic_v1':raise ValueError('explicit record62 policy')
        for name,expected in am['files'].items():
            path=a.assets/name
            if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('overlay source identity')
            overlay[name]=path
    a.out.mkdir(parents=True);objects=[];rows=[]
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'))
    for i,(rel,expected) in enumerate(meta['source_sha256'].items()):
        original=a.workspace/rel;raw=original.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('source identity '+rel)
        s=overlay[original.name].read_text() if original.name in overlay else raw.decode()
        def translate(m):
            key=m[0].lower()
            if not 0x80010000<=int(key,16)<0x80200000:return m[0]
            if key not in binding:raise ValueError('unmapped '+key+' in '+rel)
            return binding[key]
        s=re.sub(r'0x80[0-9a-fA-F]{6}',translate,s)
        if original.suffix=='.S':
            s=s.replace('ori $gp,$gp,0x5184','ori $gp,$gp,0x7684')
            if original.name=='srwf_native_tick_tail.S':
                if s.count('sw $zero,0x01ec($at)')!=1:raise ValueError('tick preimage')
                s=s.replace('sw $zero,0x01ec($at)','sw $zero,0x3b84($at)')
            if original.name=='srwf_native_alloc_exit.S':
                if s.count('lb $t0,0x1284($t0)')!=1:raise ValueError('voice-count preimage')
                s=s.replace('lb $t0,0x1284($t0)','lb $t0,0x45e8($t0)')
            if original.name=='rr0_main_pump.S':
                if s.count('lui $v0,0x8014')!=1:raise ValueError('MAIN preimage')
                s=s.replace('lui $v0,0x8014','lui $v0,0x8015')
        if a.clock and original.name=='common_entry.c':
            s='#include "main_ticks.h"\nextern int final_song_set_bound(int),final_song_tick_take(struct srmt_queue *);\nextern void final_card_music_step(void);\n'+s
            for before,after in [('if(lpr_set_bound(1))','if(final_song_set_bound(1))'),('take=srmt_take(&srwf_main_ticks)','take=final_song_tick_take(&srwf_main_ticks)'),(' srwf_layer_tick_dispatch();',' final_card_music_step();')]:
                if s.count(before)!=1:raise ValueError('clock source callsite '+before)
                s=s.replace(before,after)
        src=a.out/(str(i)+'-'+original.name);src.write_text(s);obj=src.with_suffix(src.suffix+'.o')
        subprocess.run([str(a.zig),'cc',*FLAGS,'-DSRWF_RR0_DIAGNOSTIC=1','-DSRWF_RR0_RUN_ID=1','-I',str(original.parent),*sum((['-I',str(x)] for x in includes),[]),'-c',str(src),'-o',str(obj)],check=True,env=env)
        objects.append(obj);rows.append(dict(source=rel,original_sha256=expected,source_sha256=hashlib.sha256(s.encode()).hexdigest()))
    for record in (am['added_records'] if a.assets else []):
        src=overlay[f'profile-{record}.c'];obj=a.out/(src.stem+'.extra.o')
        subprocess.run([str(a.zig),'cc',*FLAGS,*sum((['-I',str(x)] for x in includes),[]),'-c',str(src),'-o',str(obj)],check=True,env=env)
        objects.append(obj);rows.append(dict(source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
    if a.clock:
        from build_f_skip_input_probe import verify_fixed_gp
        fastmem=repo/'driver/skip/f_fastmem.c'
        generated=a.out/'fastmem.c';generated.write_text('typedef unsigned int u32; typedef unsigned char u8;\n'+fastmem.read_text())
        clock_source=repo/'driver/final/audio_clock.c'
        if a.blocking_io:
            patched=a.out/'audio_clock.c'
            patched.write_text('extern void final_card_lease(unsigned int);\n'+clock_source.read_text().replace('    ++final_card_gate[0];','    final_card_lease(state);\n    ++final_card_gate[0];'))
            clock_source=patched
        sources=[clock_source,repo/'driver/rebuild/song_clock.c',generated]
        if a.blocking_io:sources.append(repo/'driver/final/blocking_io.c')
        if a.portrait:sources.append(repo/'driver/final/portrait.c')
        if a.prologue:sources.append(repo/'driver/final/prologue.c')
        if a.battle_skip:
            sm=json.loads((a.battle_skip/'report.json').read_text())
            if sm['final_sha256']!=hashlib.sha256(exe).hexdigest() or not sm['host_tests_passed'] or not sm.get('display'):raise ValueError('Final skip component')
            for name,key in [('f_skip_probe.c','source_sha256'),('f_skip_display.c','display_source_sha256')]:
                content=(a.battle_skip/name).read_bytes()
                if hashlib.sha256(content).hexdigest()!=sm[key]:raise ValueError('skip source identity')
                (a.out/name).write_bytes(content)
            source=a.out/'battle_skip.c'
            source.write_text('extern const unsigned char final_map_script[],final_map_meta[];\n#define F_SKIP_DISPLAY\n#define F_DISPLAY_PACKETS\n#define MAP_SCRIPT ((unsigned int)final_map_script)\n#define MAP_META ((unsigned int)final_map_meta)\n#include "f_skip_probe.c"\n')
            sources.append(source)
            assembly=['.section .rodata', '.balign 4']
            for asset,label in zip(sm['assets'],('final_map_script','final_map_meta')):
                content=(a.battle_skip/asset['file']).read_bytes()
                if hashlib.sha256(content).hexdigest()!=asset['sha256']:raise ValueError('skip asset identity')
                dest=a.out/asset['file'];dest.write_bytes(content)
                assembly.extend(['.globl '+label,label+':','.incbin "'+str(dest.resolve())+'"','.balign 4'])
            asset_source=a.out/'battle_assets.S';asset_source.write_text('\n'.join(assembly)+'\n');sources.append(asset_source)
        clock_flags=[x for x in FLAGS if not x.startswith('-mcpu=')]+['-mcpu=mips1+noabicalls']
        for src in sources:
            obj=a.out/(src.stem+'.clock.o')
            subprocess.run([str(a.zig),'cc',*clock_flags,'-I',str(repo/'driver/rebuild'),*sum((['-I',str(x)] for x in includes),[]),'-c',str(src),'-o',str(obj)],check=True,env=env)
            data=obj.read_bytes();off=struct.unpack_from('<I',data,32)[0];ent,n=struct.unpack_from('<HH',data,46)
            for i in range(n):
                sh=struct.unpack_from('<10I',data,off+i*ent)
                if sh[2]&4:verify_fixed_gp(data[sh[4]:sh[4]+sh[5]])
            objects.append(obj);rows.append(dict(source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
    ld=a.out/'resident.ld';ld.write_bytes((a.baseline/'resident.ld').read_bytes());elf=a.out/'resident.elf'
    subprocess.run([str(a.zig),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,'+str(ld),*map(str,objects),'-o',str(elf)],check=True,env=env)
    if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('undefined symbols')
    (a.out/'report.json').write_text(json.dumps(dict(elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),sources=rows,linked=True,final_clock=a.clock,final_blocking_io=a.blocking_io,final_portrait=a.portrait,final_prologue=a.prologue,final_battle_skip=bool(a.battle_skip),battle_skip_component=sm if a.battle_skip else None,descriptor_count=am["total_records"] if a.assets else 56,runtime_validated=False,media_emitted=False,limits=['Component link only; validate the matching media at runtime.','Combined cold-boot runtime acceptance remains open.']+(['Final extra banks not linked yet.'] if not a.assets else ['Record62 uses an approximate bus4/EON policy.' if am['total_records']==62 else 'Record62 remains excluded.'])),indent=2)+'\n')
if __name__=='__main__':main()
