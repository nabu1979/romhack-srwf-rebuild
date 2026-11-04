#!/usr/bin/env python3
"""Append five canonical Final records to the accepted F descriptor set.
Outputs derived game data only in a fresh private directory. Does not change
existing 56 records. Record62 requires an explicit reviewed effect report.
"""
import argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
EXTRA=(28,29,30,31,59)
CID='2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab'

def section(source):
    lines=[]
    for line in source.splitlines():
        prefix=line.split('=',1)[0]
        if '=' in line and '(' not in prefix and re.match(r'^(static )?const ',line):
            line=line.replace('const ','const __attribute__((section("srconst"))) ',1)
        lines.append(line)
    return '\n'.join(lines)+'\n'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('workspace','baseline','banks','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument("--effect-report",type=Path,help="explicit record62 bus4/EON report")
    a=p.parse_args();extras=EXTRA+((62,) if a.effect_report else ());count=56+len(extras)
    if a.out.exists() or 'private' not in a.out.parts:raise ValueError('fresh private output')
    private=a.workspace/'srwf-recovery/private';sys.path.insert(0,str(private/'reconstruction-v5'))
    from prepare_canonical_candidate import verify_candidate
    from build_mips import suite
    canonical=private/'reconstruction-v5/canonical-candidate-v3';verify_candidate(canonical,CID)
    meta=json.loads((a.baseline/'build.json').read_text());originals={}
    for rel,sha in meta['source_sha256'].items():
        f=a.workspace/rel
        if hashlib.sha256(f.read_bytes()).hexdigest()!=sha:raise ValueError('baseline source '+rel)
        originals[f.name]=f
    bank_rows=json.loads(a.banks.read_text())
    if {r['ss_record'] for r in bank_rows if r['ss_record'] in extras}!=set(extras):raise ValueError('all added bank identities required')
    effect=None
    if a.effect_report:
        from prepare_final_effect62 import verify,POLICY
        effect=verify(a.effect_report,canonical)
    for row in bank_rows:
        if row['ss_record'] not in extras:continue
        cache=canonical/f"cache/record-{row['ss_record']}"
        for key,name in [('vh','staged.vh'),('vb','samples.adpcm')]:
            expected=effect[0 if key=='vh' else 1] if row['ss_record']==62 else (cache/name).read_bytes()
            if Path(row[key]).read_bytes()!=expected:raise ValueError('Final bank and descriptor generation differ')
    a.out.mkdir(parents=True)
    desc=canonical/'evidence/descriptors';full=(desc/'all65_assets.c').read_text();old=originals['assets.c'].read_text()
    # Tables contain flat rows; record declarations can contain nested arrays.
    def table(source,name):
        m=re.search(r'[^\n]*\b'+name+r'\[\d+\]=\{([^\n]+)\};',source)
        if m is None:raise ValueError('descriptor table '+name)
        return m
    additions=[]
    for line in full.splitlines():
        if 'technical_songs[' in line or 'technical_assets[' in line:continue
        ids={int(x) for x in re.findall(r'\b(?:r|record)(\d+)_',line)}
        if ids and ids<=set(extras):additions.append(line)
    assets=section('\n'.join(additions))
    # Insert declarations after includes, before baseline tables use them.
    insertion=old.index('extern const uint8_t r0_first')
    assets=old[:insertion]+assets+old[insertion:]
    for name in ('technical_songs','technical_assets'):
        src=table(full,name);dst=table(assets,name);added=[]
        for i,r in enumerate(extras,56):
            pat=(r'\{'+str(r)+r',SR_LAYER_V2,[^{}]+\}' if name=='technical_songs'
                 else r'\{&technical_songs\['+str(r)+r'\],[^{}]+\}')
            row=re.search(pat,src[1])
            if row is None:raise ValueError('missing record table row')
            added.append(row[0].replace(f'technical_songs[{r}]',f'technical_songs[{i}]'))
        replacement=dst[0].replace('[56]',f'[{count}]',1).replace(dst[1],dst[1]+','+','.join(added))
        assets=assets[:dst.start()]+replacement+assets[dst.end():]
    assets=assets.replace('technical_bank={technical_songs,56}','technical_bank={technical_songs,'+str(count)+'}').replace('i<56','i<'+str(count))
    m=re.search(r'(catalog_entries\[65\] = \{\n)(.*?)(\n\};)',assets,re.S)
    if m is None or m[2].count('&technical_songs[')!=56:raise ValueError('baseline catalogue')
    extra=[f'{{&technical_songs[{i}],&technical_assets[{i}],r{r}_source_lfo,&measured_source_tables}}' for i,r in enumerate(extras,56)]
    assets=assets[:m.start(2)]+m[2]+',\n'+',\n'.join(extra)+assets[m.end(2):]
    identity=hashlib.sha256((assets+CID).encode()).digest()
    assets,n=re.subn(r'(catalog_build_id\[32\]=)\{[^}]+\}',lambda m:m[1]+'{'+','.join(map(str,identity))+'}',assets)
    if n!=1:raise ValueError('catalogue identity')
    if effect:
        m=re.search(r'(catalog_vab_admitted\[65\]=)\{([^}]+)\}',assets)
        values=[int(x) for x in m[2].split(',')]
        if len(values)!=65 or values[62]!=0:raise ValueError('record62 admission preimage')
        values[62]=1
        assets=assets[:m.start(2)]+','.join(map(str,values))+assets[m.end(2):]
    (a.out/'assets.c').write_text(assets)
    streams=originals['streams.S'].read_text()
    for block in (desc/'streams.S').read_text().split('.balign 4\n')[1:]:
        m=re.match(r'.global r(\d+)_',block)
        if m is None or int(m[1]) not in extras:continue
        r=int(m[1])
        def input_path(match):
            old=Path(match[1]);new=desc/old.name if old.name.startswith('metadata-') else canonical/f'cache/record-{r}'/old.name
            if not new.is_file():raise ValueError('missing stream input')
            if old.is_file() and old.read_bytes()!=new.read_bytes():raise ValueError('stream path content differs')
            return '.incbin "'+str(new)+'"'
        streams+='\n.balign 4\n'+re.sub(r'\.incbin "([^"]+)"',input_path,block)
    (a.out/'streams.S').write_text(streams)
    profiles=[]
    for name,src in originals.items():
        if re.fullmatch(r'profile-\d+\.c',name):
            dst=a.out/name;dst.write_bytes(src.read_bytes());profiles.append(dst)
    for r in extras:
        dst=a.out/f'profile-{r}.c';dst.write_text(section((canonical/f'cache/record-{r}/profile.c').read_text()));profiles.append(dst)
    repo=Path(__file__).resolve().parents[1]
    sources=[repo/'driver/rebuild/emit_prepared_clocks.c',*[a.workspace/'srwf-code-recovery/driver'/('srwf_'+n+'.c') for n in ('layer_clock','layer_stream','source_tempo')],a.out/'assets.c',a.out/'streams.S',*profiles]
    sources += [private/'astra-common-converter'/x for x in ('runtime_profile/layer_profile_v2.c','runtime_lfo_bridge/source_metadata.c','runtime_lfo/source_pitch.c','lfo/scsp_lfo.c')]
    subprocess.run(['cc','-std=c11','-O2',*sum((['-I',str(x)] for x in suite.INCLUDES),[]),*map(str,sources),'-o',str(a.out/'emit-prepared')],check=True)
    with (a.out/'prepared.c').open('w') as f:subprocess.run([str(a.out/'emit-prepared')],stdout=f,check=True)
    files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in a.out.iterdir() if f.suffix in ('.c','.S')}
    (a.out/'report.json').write_text(json.dumps(dict(canonical_manifest_sha256=CID,added_records=extras,total_records=count,effect62_policy=POLICY if effect else None,files=files,prepared_validated=True,runtime_validated=False),indent=2)+'\n')

if __name__=='__main__':main()
