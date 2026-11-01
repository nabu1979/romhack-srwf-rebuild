#!/usr/bin/env python3
"""Build a bounded MAIN-tick trace in a copy of the identified F transition state."""
import argparse,ctypes,hashlib,json,os,struct,subprocess
from pathlib import Path
from build_f_skip_input_probe import verify_fixed_gp
from inspect_f_skip_state import read_state

STATE_SHA='98906e9f69612d1f1c9bda8c17456f119ae63f3a355338c70f81e2650ba3ceba'
BASE=0x80700000

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('workspace','state','out'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--max-debt',type=int,choices=(0,1,4),default=0)
    parser.add_argument('--legacy-predicate',action='store_true',help='reproduce the original control / all-debt prototype source')
    parser.add_argument('--package',type=Path,help='authenticate and observe a candidate clock instead of replacing its policy')
    parser.add_argument('--music-build',type=Path)
    args=parser.parse_args();out=args.out.resolve();repo=Path(__file__).resolve().parents[1]
    raw=args.state.read_bytes()
    delegate=0;preimage=0x0c086ee4
    if args.package:
        if args.max_debt or args.legacy_predicate or not args.music_build:raise ValueError('observe-only package needs music-build and no policy override')
        from inspect_f_skip_media_state import inspect_media
        media=json.loads((args.package/'build.json').read_text())
        inspect_media(raw,(args.package/'FCORE.bound.BIN').read_bytes(),media,json.loads(args.music_build.read_text()))
        gates=[x for x in media['resident_patches'] if x[0]==0x80211bdc]
        if len(gates)!=1:raise ValueError('one declared clock gate')
        preimage=gates[0][2];delegate=0x80000000|((preimage&0x3ffffff)<<2)
    elif hashlib.sha256(raw).hexdigest()!=STATE_SHA:raise ValueError('identified pre-transition state required')
    if out.exists() or 'private' not in out.parts:raise ValueError('fresh private output required')
    data,_=read_state(raw);data=bytearray(data);start=data.index(b'\x03\0\0\0Bus')+71
    out.mkdir(parents=True)
    source=(repo/'driver/rebuild/trace_transition_ticks.c').read_text()
    if args.legacy_predicate:source=source.replace('delta>mode','delta')
    (out/'probe.c').write_text(source)
    zig=args.workspace/'sfc-live-contract-20261009/toolchain/zig-x86_64-linux-0.16.0/zig'
    flags=['-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-msoft-float','-std=c11','-ffreestanding','-fno-builtin','-fno-stack-protector','-Os','-G0','-mno-abicalls','-fno-pic','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-check-zero-division','-Wall','-Wextra','-Werror','-mllvm','-disable-mips-delay-filler']
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(out/'global'),ZIG_LOCAL_CACHE_DIR=str(out/'local'))
    if args.package:flags+=['-DSRWF_CLOCK_DELEGATE']
    subprocess.run([str(zig),'cc',*flags,'-c',str(out/'probe.c'),'-o',str(out/'probe.o')],env=env,check=True)
    (out/'probe.ld').write_text('SECTIONS { . = 0x80700000; .text : { *(.text*) } .rodata : { *(.rodata*) } .data : { *(.data*) } .bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) } }')
    subprocess.run([str(zig),'cc','-target','mipsel-freestanding','-mcpu=mips1+noabicalls','-nostdlib','-Wl,-e,take','-Wl,-T,'+str(out/'probe.ld'),str(out/'probe.o'),'-o',str(out/'probe.elf')],env=env,check=True)
    elf=(out/'probe.elf').read_bytes();off=struct.unpack_from('<I',elf,32)[0];ent,n,_=struct.unpack_from('<HHH',elf,46)
    sections=[struct.unpack_from('<10I',elf,off+i*ent) for i in range(n)];sections=[x for x in sections if x[2]&2 and x[5]]
    for row in sections:
        if row[2]&4:verify_fixed_gp(elf[row[4]:row[4]+row[5]])
    if subprocess.check_output(['nm','-u',str(out/'probe.elf')]).strip():raise ValueError('undefined symbol')
    end=max(x[3]+x[5] for x in sections)
    if not BASE<end<BASE+0x20000:raise ValueError('probe extent')
    image=bytearray(end-BASE)
    for row in sections:
        if row[1]!=8:image[row[3]-BASE:row[3]-BASE+row[5]]=elf[row[4]:row[4]+row[5]]
    symbols={x[2]:int(x[0],16) for line in subprocess.check_output(['nm','-n',str(out/'probe.elf')],text=True).splitlines() if len(x:=line.split())==3}
    if any(data[start+0x700000:start+0x700000+len(image)]):raise ValueError('probe storage occupied')
    if struct.unpack_from('<I',data,start+0x211bdc)[0]!=preimage:raise ValueError('take caller preimage')
    patch=(0x80211bdc,preimage,0x0c000000|((symbols['take']>>2)&0x3ffffff))
    struct.pack_into('<I',data,start+0x211bdc,patch[2]);struct.pack_into('<I',image,symbols['mode']-BASE,args.max_debt)
    if args.package:struct.pack_into('<I',image,symbols['delegate']-BASE,delegate)
    data[start+0x700000:start+0x700000+len(image)]=image
    lib=ctypes.CDLL('libzstd.so.1');lib.ZSTD_compressBound.argtypes=[ctypes.c_size_t];lib.ZSTD_compressBound.restype=ctypes.c_size_t
    lib.ZSTD_compress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];lib.ZSTD_compress.restype=ctypes.c_size_t
    buf=ctypes.create_string_buffer(lib.ZSTD_compressBound(len(data)));n=lib.ZSTD_compress(buf,len(buf),bytes(data),len(data),3)
    if not n<len(buf):raise ValueError('compression')
    header=bytearray(raw[:struct.unpack_from('<I',raw,212)[0]]);struct.pack_into('<I',header,204,n)
    (out/'input.sav').write_bytes(header+buf.raw[:n]);(out/'probe.bin').write_bytes(image)
    report=dict(symbols=symbols,source_state_sha256=STATE_SHA,source_sha256=hashlib.sha256(source.encode()).hexdigest(),image_sha256=hashlib.sha256(image).hexdigest(),bytes=len(image),mode=args.max_debt,patch=patch,limits=['Fixed-state diagnostic only; no release installation.','Instrumentation runs under the original exclusion and has nonzero overhead.','Trace capacity 2048 rows; later playback continues without recording.'])
    report.update(source_state_sha256=hashlib.sha256(raw).hexdigest(),delegate=delegate)
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(report['image_sha256'])

if __name__=='__main__':main()
