#!/usr/bin/env python3
"""Compile/link a private Final resident probe from authenticated F sources.
No native hooks installed; assets retain the baseline descriptor set.
"""
import argparse,hashlib,json,os,re,subprocess,sys,struct
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('workspace','baseline','bindings','zig','out','exe'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();meta=json.loads((a.baseline/'build.json').read_text());binding=json.loads(a.bindings.read_text())
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    exe=a.exe.read_bytes()
    if hashlib.sha256(exe).hexdigest()!='94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc':raise ValueError('Final executable identity')
    for address,words in [(0x80056bbc,(0x27bdffe8,0x3c028015)),(0x800ff9d4,(0x3c018015,0xac203b84)),(0x801042e4,(0x03e00008,0x316200ff)),(0x80103d94,(0x02401021,0x8fbf0144))]:
        if struct.unpack_from('<2I',exe,address-0x80010000+0x800)!=words:raise ValueError('displaced native words')
    private=a.workspace/'srwf-recovery/private';family=private/'family-pack-work/rr0/resident-diagnostic'
    sys.path.insert(0,str(private/'reconstruction-v5'));from build_mips import FLAGS,suite
    includes=[a.baseline/'src',family/'native-switch-04/final/src',family/'stop-failure-02/quiet-fix/src',family/'stop-failure-02/quiet-fix/generation-guard',family/'src',family/'run-domain',family/'generation-guard',family/'converter/generated',private/'native-entry-reconstruction/src',*suite.INCLUDES]
    a.out.mkdir(parents=True);objects=[];rows=[]
    env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'))
    for i,(rel,expected) in enumerate(meta['source_sha256'].items()):
        original=a.workspace/rel;raw=original.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('source identity '+rel)
        s=raw.decode()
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
        src=a.out/(str(i)+'-'+original.name);src.write_text(s);obj=src.with_suffix(src.suffix+'.o')
        subprocess.run([str(a.zig),'cc',*FLAGS,'-DSRWF_RR0_DIAGNOSTIC=1','-DSRWF_RR0_RUN_ID=1','-I',str(original.parent),*sum((['-I',str(x)] for x in includes),[]),'-c',str(src),'-o',str(obj)],check=True,env=env)
        objects.append(obj);rows.append(dict(source=rel,original_sha256=expected,source_sha256=hashlib.sha256(s.encode()).hexdigest()))
    ld=a.out/'resident.ld';ld.write_bytes((a.baseline/'resident.ld').read_bytes());elf=a.out/'resident.elf'
    subprocess.run([str(a.zig),'cc','-target','mipsel-freestanding','-mcpu=mips1','-msoft-float','-nostdlib','-Wl,--no-gc-sections','-Wl,-e,srwf_psf_init','-Wl,-T,'+str(ld),*map(str,objects),'-o',str(elf)],check=True,env=env)
    if subprocess.check_output(['nm','-u',str(elf)]).strip():raise ValueError('undefined symbols')
    (a.out/'report.json').write_text(json.dumps(dict(elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),sources=rows,linked=True,runtime_validated=False,media_emitted=False,limits=['Baseline F descriptor set only; Final extra banks not linked yet.','Native hook installation, skip component and loader still pending.']),indent=2)+'\n')
if __name__=='__main__':main()
