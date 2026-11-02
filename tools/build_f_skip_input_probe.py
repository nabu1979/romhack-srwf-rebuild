#!/usr/bin/env python3
"""Rebuild a fixed-state diagnostic, with explicit checked preimages; not a release installer."""
from pathlib import Path
import subprocess, os, struct, json, ctypes, sys, hashlib
import argparse
from probe_f_battle_skip import STATE_SHA
STATE_SHAS = {STATE_SHA, 'd524ec534d8e1d07b903fbe247446ce421ebcc9cd94f3af3a608fe60fa014a40', '1ad48b2f28ae99c5a011c9d345dc143e3a84ada8e7c61c600e586af73107f72f'}

def verify_fixed_gp(code):
    """Original F callees use $gp as a program invariant; reject all uses here."""
    if len(code)%4:raise ValueError('unaligned MIPS text')
    for offset in range(0,len(code),4):
        word=struct.unpack_from('<I',code,offset)[0];op=word>>26
        if op not in (2,3) and ((word>>21)&31==28 or (word>>16)&31==28 or (op==0 and (word>>11)&31==28)):
            raise ValueError(f'original GP register used at text offset {offset:#x}')

def main():
    ap = argparse.ArgumentParser(description='Build fixed-state battle Square diagnostic; not a CHD installer')
    for n in ('workspace', 'state', 'out'):
        ap.add_argument('--' + n, type=Path, required=True)
    ap.add_argument('--pause-before-commit', action='store_true', help='diagnostic only: hold the owned VM at 89/05')
    ap.add_argument('--display', action='store_true', help='experimental native MAP display, fixed states only')
    ap.add_argument('--display-packets', action='store_true', help='isolate both MAP GPU packet pools from persistent menu sprites')
    ap.add_argument('--fresh-ticks', action='store_true', help='experimental: expire score debt beyond the four-ticket service budget')
    ap.add_argument('--song-clock', action='store_true', help='discard pre-start debt once per successful Play; preserve all playing-song ticks')
    ap.add_argument('--main-yield', action='store_true', help='bounded foreground audio service during native wait/poll calls; requires song-clock')
    ap.add_argument('--prologue', action='store_true', help='R1: up to six local new-game prologue updates per rendered frame')
    ap.add_argument('--fastmem', action='store_true', help='word-based cached native-RAM copies/clears; preserve BIOS fallback')
    ap.add_argument('--portrait-reuse', action='store_true', help='experimental: retain a visible dialogue portrait on record-zero reuse')
    ap.add_argument('--bgm-build', type=Path, help='reviewed stage23/24 BGM build; emit component only, not an old-code injected state')
    ap.add_argument('--base',type=lambda s:int(s,0),default=0x80700000,choices=(0x80700000,0x80584000,0x805c0000))
    a = ap.parse_args()
    base=a.base
    if a.display and a.pause_before_commit:raise ValueError('choose one diagnostic mode')
    if a.display_packets and not a.display:raise ValueError('display-packets requires display')
    if a.fresh_ticks and a.song_clock:raise ValueError('choose one clock policy')
    if a.main_yield and not a.song_clock:raise ValueError('main-yield requires song-clock')
    repo = Path(__file__).resolve().parents[1]
    root = a.workspace.resolve()
    out = a.out.resolve()
    if out.exists() or 'private' not in out.parts:
        raise ValueError('fresh private directory required')
    state_sha = hashlib.sha256(a.state.read_bytes()).hexdigest()
    if state_sha not in STATE_SHAS:
        raise ValueError('exact REDESIGN05 prompt state required')
    out.mkdir(parents=True)
    FLAGS = ['-target', 'mipsel-freestanding', '-mcpu=mips1+noabicalls', '-msoft-float', '-std=c11', '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-Os', '-G0', '-mno-abicalls', '-fno-pic', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-mno-check-zero-division', '-Wall', '-Wextra', '-Werror', '-mllvm', '-disable-mips-delay-filler']
    if a.display:FLAGS += ['-DF_SKIP_DISPLAY',f'-DMAP_SCRIPT={base+0x4000}u',f'-DMAP_META={base+0x9000}u']
    if a.display_packets:FLAGS += ['-DF_DISPLAY_PACKETS']
    if a.fresh_ticks:FLAGS += ['-DF_FRESH_TICKS']
    if a.song_clock:FLAGS += ['-DF_SONG_CLOCK']
    if a.main_yield:FLAGS += ['-DF_MAIN_YIELD']
    if a.fastmem:FLAGS += ['-DF_FASTMEM']
    if a.prologue:FLAGS += ['-DF_PROLOGUE']
    if a.portrait_reuse:FLAGS += ['-DF_PORTRAIT_REUSE']
    bgm_binding=None
    if a.bgm_build:
        bgm=json.loads((a.bgm_build/'build.json').read_text())
        wanted=bgm['resident_sha256']
        if wanted not in ('1ba616e5da8040c678c68a17fc86ed40d58f9f00bb116cd87f76d00144e90598', 'd1b3807ddc5eece80d33561699f47e957c846ab0efb9af887061945f009fab48', '0ebece0170fbfb2b4711d3f4c0ba387bb6835ea4abb4f3068bd9aff091400b83'):
            raise ValueError('reviewed extra-cue BGM build required')
        if bgm['resident_sha256']!=wanted or hashlib.sha256((a.bgm_build/'FCORE.BIN').read_bytes()).hexdigest()!=wanted:
            raise ValueError('reviewed stage23/24 BGM identity required')
        from f_resident_binding import FUNCTIONS
        FLAGS += [f'-D{macro}={bgm["symbols"][name]}u' for macro,name in FUNCTIONS.items()]
        if 0x80200000+bgm['resident_bytes']>base or any(end>base for _,end in bgm['zero_ranges']):
            raise ValueError('BGM image/BSS overlaps skip component')
        bgm_binding=dict(core_sha256=wanted,status=bgm['symbols']['status'],main_ticks=bgm['symbols']['srwf_main_ticks'])
        FLAGS += [f'-DF_BGM_STATUS={bgm_binding["status"]}u',f'-DF_BGM_MAIN_TICKS={bgm_binding["main_ticks"]}u']
    z = root / 'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(out / 'cache'), ZIG_LOCAL_CACHE_DIR=str(out / 'local'))
    subprocess.run([str(z), 'cc', *FLAGS, '-c', str(repo / 'driver/skip/f_skip_probe.c'), '-o', str(out / 'skip.o')], env=env, check=True)
    objects=[out/'skip.o']
    if a.fresh_ticks:
        subprocess.run([str(z),'cc',*FLAGS,'-c',str(repo/'driver/rebuild/fresh_ticks.c'),'-o',str(out/'fresh_ticks.o')],env=env,check=True)
        objects.append(out/'fresh_ticks.o')
    if a.song_clock:
        subprocess.run([str(z),'cc',*FLAGS,'-c',str(repo/'driver/rebuild/song_clock.c'),'-o',str(out/'song_clock.o')],env=env,check=True)
        objects.append(out/'song_clock.o')
    layout='SECTIONS { . = BASE_ADDRESS; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } BSS_PLACEMENT .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }'
    (out / 'skip.ld').write_text(layout.replace('BASE_ADDRESS',hex(base)).replace('BSS_PLACEMENT',f'. = {base+0xa000:#x};' if a.display_packets else ''))
    subprocess.run([str(z), 'cc', '-target', 'mipsel-freestanding', '-mcpu=mips1+noabicalls', '-msoft-float', '-nostdlib', '-Wl,-e,f_skip_enemy', '-Wl,-T,' + str(out / 'skip.ld'), *map(str,objects), '-o', str(out / 'skip.elf')], env=env, check=True)
    symbols = {x[2]: int(x[0], 16) for l in subprocess.check_output(['nm', '-n', str(out / 'skip.elf')], text=True).splitlines() if len((x := l.split())) == 3}
    if not not subprocess.check_output(['nm', '-u', str(out / 'skip.elf')]).strip():
        raise ValueError("Failed build check: not subprocess.check_output(['nm', '-u', str(out / 'skip.elf')]).strip()")
    e = (out / 'skip.elf').read_bytes()
    off = struct.unpack_from('<I', e, 32)[0]
    ent, n, _ = struct.unpack_from('<HHH', e, 46)
    rows = [struct.unpack_from('<10I', e, off + i * ent) for i in range(n)]
    for row in rows:
        if row[2]&4:verify_fixed_gp(e[row[4]:row[4]+row[5]])
    rows = [r for r in rows if r[2] & 2 and r[5]]
    end = max((r[3] + r[5] for r in rows))
    if not base < end < base+0x10000:
        raise ValueError('Failed build check: base < end < base+0x10000')
    image = bytearray(end - base)
    for r in rows:
        if r[1] != 8:
            image[r[3] - base:r[3] - base + r[5]] = e[r[4]:r[4] + r[5]]
    if a.portrait_reuse:
        offset=symbols['portrait_request_native']-base
        if image[offset:offset+16]!=struct.pack('<4I',0x27bdffc8,0xafb00018,0x0801cc56,0):
            raise ValueError('portrait request trampoline ABI')
    if a.main_yield:
        offset=symbols['main_wait_native']-base
        if image[offset:offset+16]!=struct.pack('<4I',0x3c028013,0x8c42da6c,0x08040a49,0):
            raise ValueError('VSync trampoline ABI')
    if a.pause_before_commit:
        struct.pack_into('<I', image, symbols['f_skip_pause']-base, 1)
    raw = a.state.read_bytes()
    _, n, size, off = struct.unpack_from('<4I', raw, 200)
    lib = ctypes.CDLL('libzstd.so.1')
    lib.ZSTD_decompress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
    lib.ZSTD_decompress.restype = ctypes.c_size_t
    buf = ctypes.create_string_buffer(size)
    if not lib.ZSTD_decompress(buf, size, raw[off:], n) == size:
        raise ValueError('Failed build check: lib.ZSTD_decompress(buf, size, raw[off:], n) == size')
    data = bytearray(buf.raw)
    asset_hashes = {}
    if a.display:
        if any(r[1]!=8 and r[3]+r[5]>base+0x4000 for r in rows):raise ValueError('code/data overlaps MAP script')
        if any(r[1]==8 and not (r[3]+r[5]<=base+0x4000 or (a.display_packets and r[3]>=base+0xa000)) for r in rows):raise ValueError('BSS overlaps MAP assets')
        if a.display_packets and not base+0xa000<=symbols['f_display_packets']<=end-5120:raise ValueError('private GPU packet extent')
        map_path=root.parent/'battle-skip/private/MAP_EFF.BIN'
        script=map_path.read_bytes()
        if hashlib.sha256(script).hexdigest() != '7d3d06526bb6d72e379249f1818ff722dfb03f245b6888eb6cfd32d7a1355a80':raise ValueError('MAP script identity')
        v=data.index(b'\x08\0\0\0GPU-VRAM')+12
        vram=data[v:v+0x100000]
        cache=b''.join(vram[(y*1024+832)*2:(y*1024+918)*2] for y in range(256))
        meta=cache[0x7de6:0x7ed4]+cache[0x64c0:0x66e0]
        if hashlib.sha256(meta).hexdigest() != '97cf3ed6c712958f6ec3ed1126f54d04b218e93f7cbd5b5baa8b285b8893ab7b':raise ValueError('F original MAP cache metadata identity')
        image.extend(bytes(max(0,0x9000+len(meta)-len(image))))
        image[0x4000:0x4000+len(script)]=script;image[0x9000:0x9000+len(meta)]=meta
        asset_hashes=dict(script=hashlib.sha256(script).hexdigest(),metadata=hashlib.sha256(meta).hexdigest())
    start = data.index(b'\x03\x00\x00\x00Bus') + 71
    if not not any(data[start + (base&0x7fffff):start + (base&0x7fffff) + len(image)]):
        raise ValueError('Failed build check: not any(data[start + (base&0x7fffff):start + (base&0x7fffff) + len(image)])')
    data[start + (base&0x7fffff):start + (base&0x7fffff) + len(image)] = image
    patches = [(0x127ff4, 0x80069bc4, 'f_skip_player'), (1212364, 2147913380, 'f_skip_enemy'), (1229352, 2148275028, 'f_skip_condition'), (1228316, 2148090072, 'f_skip_calculation'), (1228320, 2148095912, 'f_skip_commit')]
    for address, old, name in patches:
        if not struct.unpack_from('<I', data, start + address)[0] == old:
            raise ValueError("Failed build check: struct.unpack_from('<I', data, start + address)[0] == old")
        struct.pack_into('<I', data, start + address, symbols[name])
    resident_patches=[(0x80211d18,0x0c0841d1,0x0c000000|((symbols['f_card_music_step']>>2)&0x03ffffff))]
    if a.fresh_ticks:resident_patches.append((0x80211bdc,0x0c086ee4,0x0c000000|((symbols['f_fresh_tick_take']>>2)&0x03ffffff)))
    if a.song_clock:
        if struct.unpack_from('<I',data,start+0x2111d0)[0]!=0x24040001:raise ValueError('successful Play bound=1 callsite')
        resident_patches += [(0x80211bdc,0x0c086ee4,0x0c000000|((symbols['f_song_tick_take']>>2)&0x03ffffff)),
                             (0x802111d4,0x0c083fe4,0x0c000000|((symbols['f_song_set_bound']>>2)&0x03ffffff))]
    for address,old,new in resident_patches:
        if struct.unpack_from('<I',data,start+(address&0x7fffff))[0]!=old:raise ValueError('REDESIGN05 score call preimage')
        struct.pack_into('<I',data,start+(address&0x7fffff),new)
    if a.bgm_build:
        # The historical input state supplies only MAP assets/native preimages.
        # No state is emitted for this mode. Bind live calls to the new ELF.
        from f_resident_binding import call_gates
        gates=call_gates(a.bgm_build,bgm,(a.bgm_build/'FCORE.BIN').read_bytes())
        if a.fresh_ticks:gates[1]=(*gates[1][:2],'f_fresh_tick_take')
        if not (a.song_clock or a.fresh_ticks):gates=gates[:1]
        elif not a.song_clock:gates=gates[:2]
        resident_patches=[(address,before,0x0c000000|((symbols[name]>>2)&0x03ffffff)) for address,before,name in gates]
    portrait_patches=[]
    if a.portrait_reuse:
        portrait_patches=[(0x80073150,0x27bdffc8,0x08000000|((symbols['f_portrait_request']>>2)&0x03ffffff)),
                          (0x80073154,0xafb00018,0),
                          (0x80127ffc,0x8006a090,symbols['f_portrait_finish'])]
        for address,old,new in portrait_patches:
            if struct.unpack_from('<I',data,start+(address&0x7fffff))[0]!=old:raise ValueError('portrait hook preimage')
            struct.pack_into('<I',data,start+(address&0x7fffff),new)
    wait_patches=[]
    if a.main_yield:
        wait_patches=[(0x8010291c,0x3c028013,0x08000000|((symbols['f_main_wait']>>2)&0x03ffffff)),
                      (0x80102920,0x8c42da6c,0)]
        for address,old,new in wait_patches:
            if struct.unpack_from('<I',data,start+(address&0x7fffff))[0]!=old:raise ValueError('VSync entry preimage')
            struct.pack_into('<I',data,start+(address&0x7fffff),new)
    memory_patches=[]
    if a.fastmem:
        for address,name,service in ((0x8010ec1c,'f_memcpy',42),(0x8010ec2c,'f_memset',43)):
            if struct.unpack_from('<3I',data,start+(address&0x7fffff))!=(0x240a00a0,0x01400008,0x24090000|service):raise ValueError('BIOS memory veneer ABI')
            memory_patches += [(address,0x240a00a0,0x08000000|((symbols[name]>>2)&0x03ffffff)),(address+4,0x01400008,0)]
        for address,old,new in memory_patches:struct.pack_into('<I',data,start+(address&0x7fffff),new)
    prologue_patches=[]
    if a.prologue:
        prologue_patches=[(0x800f0054,0x0c03c2f4,0x0c000000|((symbols['f_prologue_update']>>2)&0x03ffffff))]
        for address,old,new in prologue_patches:
            if struct.unpack_from('<I',data,start+(address&0x7fffff))[0]!=old:raise ValueError('prologue final visual call preimage')
            struct.pack_into('<I',data,start+(address&0x7fffff),new)
    lib.ZSTD_compressBound.argtypes = [ctypes.c_size_t]
    lib.ZSTD_compressBound.restype = ctypes.c_size_t
    lib.ZSTD_compress.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    lib.ZSTD_compress.restype = ctypes.c_size_t
    dst = ctypes.create_string_buffer(lib.ZSTD_compressBound(size))
    l = lib.ZSTD_compress(dst, len(dst), bytes(data), size, 3)
    if not l < len(dst):
        raise ValueError('Failed build check: l < len(dst)')
    h = bytearray(raw[:off])
    struct.pack_into('<I', h, 204, l)
    if not a.bgm_build:
        (out / 'input.sav').write_bytes(h + dst.raw[:l])
    (out / 'skip.bin').write_bytes(image)
    (out / 'build.json').write_text(json.dumps(dict(base=base,fresh_ticks=a.fresh_ticks,resident_patches=resident_patches,code_ranges=[[r[3],r[3]+r[5]] for r in rows if r[2]&4],zero_ranges=[[r[3],r[3]+r[5]] for r in rows if r[1]==8],symbols=symbols, bytes=len(image), pause_before_commit=a.pause_before_commit, display=a.display, assets=asset_hashes, sha256=hashlib.sha256(image).hexdigest(), patches=patches, source_sha256=hashlib.sha256((repo / 'driver/skip/f_skip_probe.c').read_bytes()).hexdigest(), input_state_sha256=state_sha, fixed_gp_verified=True, source_files_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [repo/'driver/skip/f_skip_probe.c',repo/'driver/skip/f_skip_display.c']+([repo/'driver/rebuild/fresh_ticks.c',repo/'driver/rebuild/fresh_ticks.h',repo/'driver/rebuild/main_ticks.h'] if a.fresh_ticks else [])}, limits=['Fixed-state injection only; no cold-boot loader or media integration.', 'Placement is isolated for this diagnostic; a zero span alone is not a general lifetime proof.']), indent=2))
    if a.portrait_reuse:
        report=json.loads((out/'build.json').read_text())
        report.update(portrait_reuse=True,portrait_patches=portrait_patches)
        report['source_files_sha256']['f_portrait.c']=hashlib.sha256((repo/'driver/skip/f_portrait.c').read_bytes()).hexdigest()
        (out/'build.json').write_text(json.dumps(report,indent=2))
    if a.song_clock:
        report=json.loads((out/'build.json').read_text());report['song_clock']=True
        for name in ('song_clock.c','song_clock.h','main_ticks.h'):
            report['source_files_sha256'][name]=hashlib.sha256((repo/'driver/rebuild'/name).read_bytes()).hexdigest()
        (out/'build.json').write_text(json.dumps(report,indent=2))
    if a.main_yield:
        report=json.loads((out/'build.json').read_text())
        report.update(main_yield=True,wait_patches=wait_patches)
        report['source_files_sha256']['f_main_yield.c']=hashlib.sha256((repo/'driver/skip/f_main_yield.c').read_bytes()).hexdigest()
        (out/'build.json').write_text(json.dumps(report,indent=2))
    if a.fastmem:
        report=json.loads((out/'build.json').read_text());report.update(fastmem=True,memory_patches=memory_patches)
        report['source_files_sha256']['f_fastmem.c']=hashlib.sha256((repo/'driver/skip/f_fastmem.c').read_bytes()).hexdigest()
        (out/'build.json').write_text(json.dumps(report,indent=2))
    if a.prologue:
        report=json.loads((out/'build.json').read_text());report.update(prologue=True,prologue_patches=prologue_patches)
        report['source_files_sha256']['f_prologue.c']=hashlib.sha256((repo/'driver/skip/f_prologue.c').read_bytes()).hexdigest()
        (out/'build.json').write_text(json.dumps(report,indent=2))
    if a.display_packets:
        report=json.loads((out/'build.json').read_text());report['display_packets']=True
        report['private_packet_range']=[symbols['f_display_packets'],symbols['f_display_packets']+5120]
        (out/'build.json').write_text(json.dumps(report,indent=2))
    report=json.loads((out/'build.json').read_text())
    report['bgm_binding']=bgm_binding
    report['source_files_sha256']['f_bgm_binding.h']=hashlib.sha256((repo/'driver/skip/f_bgm_binding.h').read_bytes()).hexdigest()
    if a.bgm_build:report['limits'].append('No injected state emitted: alternate BGM binding requires integrated media cold boot.')
    (out/'build.json').write_text(json.dumps(report,indent=2))
    print(symbols)

if __name__ == "__main__":
    main()
