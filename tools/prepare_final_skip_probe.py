#!/usr/bin/env python3
"""Build an isolated Final Square/VM diagnostic, without display or installation.
The source retains F's owner/phase guards and calls native calculation/commit.
Runtime state injection and production hooks are intentionally separate.
"""
import argparse,hashlib,json,re,struct,subprocess,os
from pathlib import Path
from inspect_final_skip_contract import FINAL_SHA
from build_f_skip_input_probe import verify_fixed_gp

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('exe','contract','zig','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument("--base",type=lambda x:int(x,0),choices=[0x80700000,0x80710000],default=0x80700000)
    a=p.parse_args();exe=a.exe.read_bytes();m=json.loads(a.contract.read_text())
    if hashlib.sha256(exe).hexdigest()!=FINAL_SHA or m['final_sha256']!=FINAL_SHA:raise ValueError('Final identity')
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    # Selected menu byte is indexed by menu ID, not a copied F structure offset.
    checks={0x8006ba50:0x3c038014,0x8006ba54:0x90637ab4,0x8006ba58:0x244244e0,0x8006ba5c:0x00621821,0x8006ba60:0x90650000}
    for address,word in checks.items():
        if struct.unpack_from('<I',exe,address-0x80010000+2048)[0]!=word:raise ValueError('Final menu selection contract')
    mapping={int(r['f_address'],16):int(r['candidates'][0],16) for r in m['globals'] if r['resolved']}
    mapping.update({int(r['f_entry'],16):int(r['final_entry'],16) for r in m['handlers']})
    mapping.update({int(r['f_return'],16):int(r['final_return'],16) for r in m['confirmation_returns']})
    for old,key in [(0x80011ac3,'player_operand'),(0x80011a4e,'enemy_operand'),(0x80011b53,'condition_operand'),(0x80011be7,'commit_operand'),(0x80011b8b,'commit_parent_return')]:mapping[old]=int(m['script'][key],16)
    for offset in (4,20,24):mapping[0x801479c8+offset]=mapping[0x801479c8]+offset
    mapping[0x8014a3d3]=mapping[0x8014a3c8]+11
    repo=Path(__file__).resolve().parents[1];original=(repo/'driver/skip/f_skip_probe.c').read_text()
    source=original[:original.index('/* Original card-info')]+original[original.index('static int owner'):]
    source=source[:source.index('#ifdef F_PORTRAIT_REUSE')].replace('#include "f_bgm_binding.h"','')
    def replace(s):return re.sub(r'0x[0-9a-fA-F]{8}',lambda x:hex(mapping.get(int(x[0],16),int(x[0],16))),s)
    source=replace(source)
    allowed=set(mapping.values())|{0x80010000,0x801ff9c0,0x801fe200}
    if any(int(x,16) not in allowed for x in re.findall(r'0x80[0-9a-fA-F]{6}',source)):raise ValueError('unmapped native constant')
    test=replace((repo/'driver/skip/test_f_skip_probe.c').read_text())
    a.out.mkdir();(a.out/'f_skip_probe.c').write_text(source);(a.out/'test.c').write_text(test)
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(a.out/'test.c'),'-o',str(a.out/'test')],check=True)
    subprocess.run([str(a.out/'test')],check=True)
    flags=['-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler']
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'))
    obj=a.out/'skip.o';elf=a.out/'skip.elf';ld=a.out/'skip.ld'
    subprocess.run([str(a.zig),'cc',*flags,'-c',str(a.out/'f_skip_probe.c'),'-o',str(obj)],env=env,check=True)
    ld.write_text(('SECTIONS { . = BASE; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }').replace('BASE',hex(a.base)))
    subprocess.run([str(a.zig),'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-nostdlib','-Wl,-e,f_skip_enemy','-Wl,-T,'+str(ld),str(obj),'-o',str(elf)],env=env,check=True)
    if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('undefined symbol')
    data=elf.read_bytes();off=struct.unpack_from('<I',data,32)[0];ent,n=struct.unpack_from('<HH',data,46)
    sections=[struct.unpack_from('<10I',data,off+i*ent) for i in range(n)]
    for row in sections:
        if row[2]&4:verify_fixed_gp(data[row[4]:row[4]+row[5]])
    end=max(r[3]+r[5] for r in sections if r[2]&2 and r[5])
    if not a.base<end<a.base+0x10000:raise ValueError('probe range')
    report=dict(base=a.base,final_sha256=FINAL_SHA,source_sha256=hashlib.sha256(source.encode()).hexdigest(),elf_sha256=hashlib.sha256(data).hexdigest(),end=hex(end),host_tests_passed=True,gp_unused=True,display=False,installed=False,runtime_validated=False,menu_evidence={hex(k):hex(v) for k,v in checks.items()},limits=['Isolated diagnostic component, not a release implementation.','Actual Final battle captures and display ownership checks remain required.'])
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
