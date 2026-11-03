#!/usr/bin/env python3
"""Generate authenticated private Final C overlays; assembly remains unported.
Compile-only components, never a complete driver or media installer.
"""
import argparse,hashlib,json,re,os,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('workspace','build','bindings','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--zig',type=Path)
    a=p.parse_args();meta=json.loads(a.build.read_text());bindings=json.loads(a.bindings.read_text())
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    prepared=[]
    for rel,expected in meta['source_sha256'].items():
        src=a.workspace/rel
        if src.suffix!='.c':continue
        raw=src.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('source identity '+rel)
        s=raw.decode();refs=set(re.findall(r'0x80[0-9a-fA-F]{6}',s));relevant={x for x in refs if 0x80010000<=int(x,16)<0x80200000}
        if not relevant:continue
        missing={x for x in relevant if x.lower() not in bindings}
        if missing:raise ValueError('unresolved '+str(missing))
        out=re.sub(r'0x80[0-9a-fA-F]{6}',lambda m:bindings.get(m[0].lower(),m[0]),s)
        prepared.append((src,out,sorted(relevant),expected))
    a.out.mkdir(parents=True);rows=[]
    for i,(src,s,refs,expected) in enumerate(prepared):
        dst=a.out/(str(i)+'-'+src.name);dst.write_text(s)
        rows.append(dict(source=str(src),source_sha256=expected,output=str(dst),output_sha256=hashlib.sha256(s.encode()).hexdigest(),references=refs))
    if a.zig:
        private=a.workspace/'srwf-recovery/private';family=private/'family-pack-work/rr0/resident-diagnostic'
        sys.path.insert(0,str(private/'reconstruction-v5'))
        from build_mips import FLAGS,suite
        includes=[a.build.parent/'src',family/'native-switch-04/final/src',family/'stop-failure-02/quiet-fix/src',family/'stop-failure-02/quiet-fix/generation-guard',family/'src',family/'run-domain',family/'generation-guard',family/'converter/generated',private/'native-entry-reconstruction/src',*suite.INCLUDES]
        env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(a.out/'cache'),ZIG_LOCAL_CACHE_DIR=str(a.out/'local'))
        for row in rows:
            src=Path(row['output']);obj=src.with_suffix('.o')
            subprocess.run([str(a.zig),'cc',*FLAGS,'-DSRWF_RR0_DIAGNOSTIC=1','-DSRWF_RR0_RUN_ID=1','-I',str(Path(row['source']).parent),*sum((['-I',str(x)] for x in includes),[]),'-c',str(src),'-o',str(obj)],env=env,check=True)
            row['object_sha256']=hashlib.sha256(obj.read_bytes()).hexdigest()
    (a.out/'report.json').write_text(json.dumps(dict(components=rows,assembly_ported=False,headers_ported=False,linked=False,runtime_validated=False),indent=2)+'\n')
if __name__=='__main__':main()
