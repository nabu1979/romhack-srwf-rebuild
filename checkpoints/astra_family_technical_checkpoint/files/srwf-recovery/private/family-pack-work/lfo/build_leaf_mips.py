"""Fresh unconnected MIPS-I leaf fixture; never a game/IRQ/media link."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys

P = Path(__file__).resolve().parent
ROOT = P.parents[3]
D = ROOT / 'srwf-code-recovery/driver'
F = ROOT / 'srwf-recovery/private/reconstruction-v5'
sys.path.insert(0, str(F))
from build_mips import FLAGS


def sha(b): return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True)
    out = ap.parse_args().out.resolve(); out.mkdir(parents=True, exist_ok=False)
    z = ROOT / 'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
    lock = json.loads((ROOT / 'srwf-recovery/private/astra-common-converter/common-current/SOURCE_LOCK.json').read_text())
    assert sha(z.read_bytes()) == lock['zig_binary_sha256']
    sources = [P/'fast_pitch.c', P/'probe_pitch.c'] + [D/n for n in (
        'srwf_voice_lease.c','srwf_voice_shadow.c','srwf_owned_voice.c',
        'srwf_release_tail.c','srwf_freestanding.c')]
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(out/'zig-global'),
               ZIG_LOCAL_CACHE_DIR=str(out/'zig-local'))
    objects = []
    for i, source in enumerate(sources):
        obj = out / f'{i}-{source.stem}.o'; objects.append(obj)
        subprocess.run([str(z),'cc',*FLAGS,'-I',str(P),'-I',str(D),
                        '-c',str(source),'-o',str(obj)],env=env,check=True)
    ld = out/'leaf.ld'
    ld.write_text('''ENTRY(fpp_apply_locked)
SECTIONS { . = 0x80200000; .text : { *(.text*) } .rodata : { *(.rodata*) }
 .data : { *(.data*) } .got : { *(.got*) }
 . = ALIGN(16); __bss_start = .; .bss : { *(.bss*) *(COMMON) } __bss_end = .;
 /DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) } }
''')
    elf = out/'leaf.elf'
    subprocess.run([str(z),'cc','-target','mipsel-freestanding','-mcpu=mips1',
                    '-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-T,'+str(ld),
                    *map(str,objects),'-o',str(elf)],env=env,check=True)
    assert not subprocess.check_output(['nm','-u',str(elf)]).strip()
    sy = {f[2]:int(f[0],16) for line in subprocess.check_output(['nm','-n',str(elf)],text=True).splitlines()
          if len(f:=line.split()) == 3}
    data = elf.read_bytes(); shoff=struct.unpack_from('<I',data,32)[0]
    ent,n,strings=struct.unpack_from('<HHH',data,46)
    rows=[struct.unpack_from('<10I',data,shoff+i*ent)for i in range(n)]
    sr=rows[strings]; names=data[sr[4]:sr[4]+sr[5]]
    sections={names[r[0]:].split(b'\0')[0].decode():r for r in rows}
    alloc=[r for r in rows if r[2]&2 and r[5]]
    base=min(r[3]for r in alloc);end=max(r[3]+r[5]for r in alloc)
    assert base==0x80200000 and end<0x80210000
    image=bytearray((end-base+2047)&~2047)
    for r in alloc:
        if r[1]==1:image[r[3]-base:r[3]-base+r[5]]=data[r[4]:r[4]+r[5]]
        else:assert r[1]==8
    (out/'FCORE.BIN').write_bytes(image)
    report=dict(status='UNCONNECTED_LEAF_FIXTURE_LINKED',resident_sha256=sha(image),
        symbols=sy,code_ranges=[[sections['.text'][3],sections['.text'][3]+sections['.text'][5]]],
        zero_ranges=[[sy['__bss_start'],sy['__bss_end']]],resident_bytes=len(image),
        toolchain_sha256=lock['zig_binary_sha256'],flags=FLAGS,
        source_sha256={str(s.relative_to(ROOT)):sha(s.read_bytes())for s in sources},
        unresolved_symbols=[],limits=['Synthetic leaf fixture only, not production resident.',
            'No IRQ wrapper/installer/timing qualification or actual MMIO mapping.'])
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ('status','resident_bytes','unresolved_symbols')}))


if __name__=='__main__':main()
