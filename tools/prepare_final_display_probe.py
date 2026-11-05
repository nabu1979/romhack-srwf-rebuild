#!/usr/bin/env python3
"""Build a private Final MAP display experiment on the guarded skip component.
Final scripts and captured cache metadata remain private. This emits no media.
"""
import argparse,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
from inspect_f_skip_state import read_state
from build_f_skip_input_probe import verify_fixed_gp
from inspect_final_skip_contract import FINAL_SHA

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('exe','contract','display-contract','zig','map','state','boot','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();repo=Path(__file__).resolve().parents[1];exe=a.exe.read_bytes();dm=json.loads(a.display_contract.read_text())
    if hashlib.sha256(exe).hexdigest()!=FINAL_SHA or dm['final_sha256']!=FINAL_SHA:raise ValueError('Final identity')
    script=a.map.read_bytes()
    if hashlib.sha256(script).hexdigest()!='790006603397ca0e963fcab5bbae4caca6573707c9389aef883b7bbc3fcc7534':raise ValueError('Final MAP identity')
    for r in dm['map_scripts']:
        pos=int(r['final_offset'],16)
        if hashlib.sha256(script[pos:pos+r['bytes']]).hexdigest()!=r['sha256']:raise ValueError('subscript identity')
    subprocess.run([sys.executable,str(repo/'tools/prepare_final_skip_probe.py'),'--exe',str(a.exe),'--contract',str(a.contract),'--zig',str(a.zig),'--base','0x80710000','--out',str(a.out)],check=True)
    subprocess.run([sys.executable,str(repo/'tools/inspect_final_boot_probe.py'),'--state',str(a.state),'--boot',str(a.boot),'--out',str(a.out/'audio-auth.json')],check=True)
    data,ram=read_state(a.state.read_bytes())
    # The original renderer's pools retain their geometry in this Final capture.
    header=0x1514c8
    if struct.unpack_from('<6I',ram,header+16)!=(0x801862e8,0x801906e8,0x8018fce8,0x8018e0e8,0x8018d0e8,0x8018cce8):raise ValueError('Final renderer pool geometry')
    mapping={int(r['f_address'],16):int(r['candidates'][0],16) for r in dm['globals'] if r['resolved']}
    for r in dm['functions']:
        if len(r['candidates'])!=1:raise ValueError('ambiguous display function')
        mapping[int(r['f_address'],16)]=int(r['candidates'][0],16)
    mapping.update({0x80146af8:0x801516d0,0x80146cf8:0x801518d0,0x8014fcda:0x8015585a})
    # This scratch halfword array is context+0x82a, indexed by native VM ops.
    checks={0x80066154:0x24635030,0x80066164:0x9462082a,0x80066178:0xa462082a}
    for address,word in checks.items():
        if struct.unpack_from('<I',exe,address-0x80010000+2048)[0]!=word:raise ValueError('renderer scratch member')
    source=(repo/'driver/skip/f_skip_display.c').read_text()
    source=re.sub(r'0x[0-9a-fA-F]{8}',lambda m:hex(mapping.get(int(m[0],16),int(m[0],16))),source)
    for old,new in [('0x12ba','0x12dc'),('0x1370','0x1392'),('0x1521','0x1553'),('0x15c3','0x15f5')]:source=source.replace(old,new)
    # Native OT insertion prepends packets: emit foreground first so the GPU
    # draws the offset shadow before the foreground. The opposite order erases
    # one-pixel strokes of MISS even with correct atlas UV/CLUT values.
    if source.count('pass?230:231')!=1 or source.count('-(1-pass)')!=2:raise ValueError('MISS draw order preimage')
    source=source.replace('pass?230:231','pass?231:230').replace('-(1-pass)','-pass')
    (a.out/'f_skip_display.c').write_text(source)
    subprocess.run([sys.executable,str(repo/'tools/test_final_miss_descriptors.py'),'--source',str(a.out/'f_skip_display.c')],check=True)
    # Cache layout is a diagnostic candidate. Its actual digits and palette
    # must be checked on screen before any release acceptance.
    marker=b'\x08\0\0\0GPU-VRAM'
    if data.count(marker)!=1:raise ValueError('VRAM marker')
    pos=data.index(marker)+12;vram=data[pos:pos+0x100000]
    cache=b''.join(vram[(y*1024+832)*2:(y*1024+918)*2] for y in range(256))
    meta=cache[0x7de6:0x7ed4]+cache[0x64c0:0x66e0]
    if len(meta)!=782:raise ValueError('cache metadata size')
    flags=['-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler','-DF_SKIP_DISPLAY','-DF_DISPLAY_PACKETS','-DMAP_SCRIPT=0x80720000u','-DMAP_META=0x8072b000u']
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'));obj=a.out/'skip.o';elf=a.out/'skip.elf'
    subprocess.run([str(a.zig),'cc',*flags,'-c',str(a.out/'f_skip_probe.c'),'-o',str(obj)],env=env,check=True)
    subprocess.run([str(a.zig),'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-nostdlib','-Wl,-e,f_skip_enemy','-Wl,-T,'+str(a.out/'skip.ld'),str(obj),'-o',str(elf)],env=env,check=True)
    if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('undefined symbol')
    elfdata=elf.read_bytes();off=struct.unpack_from('<I',elfdata,32)[0];ent,n=struct.unpack_from('<HH',elfdata,46);sections=[struct.unpack_from('<10I',elfdata,off+i*ent) for i in range(n)]
    for r in sections:
        if r[2]&4:verify_fixed_gp(elfdata[r[4]:r[4]+r[5]])
    if max(r[3]+r[5] for r in sections if r[2]&2 and r[5])>0x80720000:raise ValueError('MAP asset overlap')
    assets=[]
    for name,address,payload in [('map-script.bin',0x80720000,script),('map-meta.bin',0x8072b000,meta)]:
        (a.out/name).write_bytes(payload);assets.append(dict(file=name,address=address,sha256=hashlib.sha256(payload).hexdigest()))
    report=json.loads((a.out/'report.json').read_text());report.update(display=True,elf_sha256=hashlib.sha256(elfdata).hexdigest(),display_source_sha256=hashlib.sha256(source.encode()).hexdigest(),end=hex(0x8072b000+len(meta)),assets=assets,cache_metadata_validated=False,metadata_state_sha256=hashlib.sha256(a.state.read_bytes()).hexdigest(),scratch_evidence={hex(k):hex(v) for k,v in checks.items()})
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
