#!/usr/bin/env python3
"""Build F's guarded portrait-reuse fix against checked Final entry points."""
import argparse,hashlib,json,os,struct,subprocess
from pathlib import Path
from inspect_final_skip_contract import FINAL_SHA
from build_f_skip_input_probe import verify_fixed_gp

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('exe','zig','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();exe=a.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest()!=FINAL_SHA:raise ValueError('Final EXE')
    checks={0x800760fc:0x27bdffc8,0x80076100:0xafb00018,0x8012a454:0x8006cb58}
    for address,word in checks.items():
        if struct.unpack_from('<I',exe,address-0x80010000+2048)[0]!=word:raise ValueError('portrait preimage')
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    a.out.mkdir();repo=Path(__file__).resolve().parents[1]
    def adapt(s):
        for old,new in [('0x80073158','0x80076104'),('0x8006fdb4','0x80072d60'),('0x8006a090','0x8006cb58'),('0x801454a8','0x80147974'),('0x801454a9','0x80147975')]:s=s.replace(old,new)
        return s
    source=adapt((repo/'driver/skip/f_portrait.c').read_text());(a.out/'f_portrait.c').write_text(source)
    test=adapt((repo/'driver/skip/test_f_portrait.c').read_text());(a.out/'test.c').write_text(test)
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(a.out/'test.c'),'-o',str(a.out/'test')],check=True);subprocess.run([str(a.out/'test')],check=True)
    unit='typedef unsigned int u32; typedef unsigned char u8;\n#define M(a,t) (*(volatile t *)(a))\nstatic u32 native_call(u32 a){return ((u32(*)(void))a)();}\n'+source
    if (repo/'driver/final/portrait.c').read_text()!=unit:raise ValueError('production portrait source differs from tested adaptation')
    (a.out/'portrait.c').write_text(unit)
    flags=['-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler']
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'));obj=a.out/'portrait.o';elf=a.out/'skip.elf';ld=a.out/'probe.ld'
    subprocess.run([str(a.zig),'cc',*flags,'-c',str(a.out/'portrait.c'),'-o',str(obj)],env=env,check=True)
    ld.write_text('SECTIONS { . = 0x80700000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }')
    subprocess.run([str(a.zig),'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-nostdlib','-Wl,-e,f_portrait_request','-Wl,-T,'+str(ld),str(obj),'-o',str(elf)],env=env,check=True)
    if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('undefined symbol')
    data=elf.read_bytes();off=struct.unpack_from('<I',data,32)[0];ent,n=struct.unpack_from('<HH',data,46);sections=[struct.unpack_from('<10I',data,off+i*ent) for i in range(n)]
    for row in sections:
        if row[2]&4:verify_fixed_gp(data[row[4]:row[4]+row[5]])
    end=max(r[3]+r[5] for r in sections if r[2]&2 and r[5])
    report=dict(kind='portrait',final_sha256=FINAL_SHA,source_sha256=hashlib.sha256(unit.encode()).hexdigest(),elf_sha256=hashlib.sha256(data).hexdigest(),end=hex(end),host_tests_passed=True,gp_unused=True,display=False,installed=False,runtime_validated=False)
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
