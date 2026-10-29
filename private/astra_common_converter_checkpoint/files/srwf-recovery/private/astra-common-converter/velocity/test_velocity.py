"""Differential check against original local 68000 decoder, no embedded game data."""
from pathlib import Path
import hashlib, importlib.util, json, os, random, struct, subprocess, sys, unittest
from velocity import driver_v220_velocity
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TOOL = ROOT / 'srwf-recovery/private/toolchain/ssfplay-a28e0d7'
SOURCE = TOOL / 'niekvlessert-ssfplay_tools-a28e0d7'
INPUT = ROOT / 'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
DRIVER_SHA = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
BGM_SHA = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'

def sha(data): return hashlib.sha256(data).hexdigest()
def decode(table): return [table[i] for i in (0,3,6,9)], [table[i] for i in (1,4,7)], [table[i] for i in (2,5,8)]
def evaluate(v, table): return driver_v220_velocity(v, *decode(table))

def build_oracle():
    """Rebuild from pinned approved source, rather than trusting a stale .o."""
    manifest=json.loads((ROOT/'srwf-code-recovery/tools/ssf_reference_source_manifest.json').read_text())
    checked=[]
    # Include the unchanged CPU and all approved support headers/config inputs.
    for row in manifest['blobs']:
        path=SOURCE/row['path']
        data=os.readlink(path).encode() if row['mode']=='120000' else path.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['sha'], row['path']
        checked.append(row['path'])
    flags=['-fsigned-char','-fwrapv','-fno-fast-math','-DHAVE_CONFIG_H=1','-DMDFN_DISABLE_PICPIE_ERRWARN=1','-DMDFN_DISABLE_NO_OPT_ERRWARN=1','-I'+str(TOOL/'build/generated'),'-I'+str(SOURCE/'mednafen/include')]
    commands=[['c++','-std=c++11','-O1',*flags,'-ffunction-sections','-fdata-sections','-c',str(SOURCE/'mednafen/src/hw_cpu/m68k/m68k.cpp'),'-o',str(HERE/'m68k-oracle.o')],['c++','-std=c++17','-O2',*flags,str(HERE/'velocity_oracle.cpp'),str(HERE/'m68k-oracle.o'),'-Wl,--gc-sections','-o',str(HERE/'velocity_oracle')]]
    for command in commands: subprocess.run(command,check=True)
    return dict(approved_source_commit='a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d',verified_source_blobs=len(checked),commands=commands,oracle_sha256=sha((HERE/'velocity_oracle').read_bytes()))

class Validation(unittest.TestCase):
    def test_legacy_exact(self):
        spec=importlib.util.spec_from_file_location('old',ROOT/'srwf-code-recovery/tools/ss_control_analysis.py')
        sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'));old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
        table=([8,17,27,35],[0,13,64],[68,98,113])
        self.assertEqual([driver_v220_velocity(v,*table) for v in range(128)], [old.driver_v220_velocity(v,*table) for v in range(128)])
    def test_bad_inputs(self):
        valid=([8,17,27,35],[0,13,64],[68,98,113])
        for v in (-1,128,1.0,True):
            with self.assertRaises(ValueError): driver_v220_velocity(v,*valid)
        for bad in (([8],valid[1],valid[2]),([256,0,0,0],valid[1],valid[2]),(valid[0],[0,1,-1],valid[2]),(valid[0],valid[1],[False,0,0])):
            with self.assertRaises(ValueError): driver_v220_velocity(1,*bad)

def differential():
    driver=(INPUT/'SDDRVS.TSK').read_bytes();raw=(INPUT/'BGM.BIN').read_bytes()
    assert sha(driver)==DRIVER_SHA and sha(raw)==BGM_SHA
    build=build_oracle()
    tables={}
    for rec in range(65):
        start,end=struct.unpack_from('>2I',raw,rec*16);tone=raw[start:end];vel,peg=struct.unpack_from('>2H',tone,2)
        for idx,off in enumerate(range(vel,peg,10)):
            table=tuple(tone[off:off+10]);assert len(table)==10
            tables.setdefault(table,[]).append((rec,idx))
    cases=[];observed=[]
    for table,refs in tables.items():
        before=len(cases)
        for seed in (0,0xffffffff):
            for v in range(128): cases.append((v,seed,table))
        observed.append(dict(table_sha256=sha(bytes(table)),record_table_refs=refs,cases=len(cases)-before))
    observed_cases=len(cases)
    # Exercise every slope opcode with byte-domain bases, wrap, multiply and
    # divide edge cases. These are authored synthetic tables, not source assets.
    for slope in range(256):
        for base in (0,1,63,64,127,128,191,192,255):
            table=(slope,0,base,slope,0,base,slope,0,base,slope)
            for v in range(128): cases.append((v,slope,table))
    # Random tables add arbitrary breakpoint order and branch selection.
    rng=random.Random(0x2203554)
    for _ in range(20000): cases.append((rng.randrange(128),rng.randrange(2**32),tuple(rng.randrange(256) for _ in range(10))))
    data=''.join(' '.join(map(str,(v,seed,*table)))+'\n' for v,seed,table in cases)
    result=subprocess.run([str(HERE/'velocity_oracle'),str(INPUT/'SDDRVS.TSK')],input=data,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    got=list(map(int,result.stdout.splitlines()));assert len(got)==len(cases)
    for i,((v,seed,table),actual) in enumerate(zip(cases,got)):
        expected=evaluate(v,table)
        assert expected==actual, dict(case=i,v=v,seed=seed,table=table,expected=expected,actual=actual)
    report=dict(status='PASS: model equals unchanged pinned M68K execution of original driver',driver_sha256=DRIVER_SHA,bgm_sha256=BGM_SHA,entry_pc='0x3554',stop_pc='0x35fc',unique_source_tables=len(tables),source_record_table_instances=sum(map(len,tables.values())),source_cases=observed_cases,synthetic_cases=len(cases)-observed_cases,total_cases=len(cases),mismatches=0,legacy_128_values_unchanged=True,source_tables=observed,build=build,scope='Velocity table arithmetic only; no gain/TL, audio, profile/media integration or listening acceptance')
    (HERE/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_tables','build')},indent=2))

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Validation)
    if not unittest.TextTestRunner().run(suite).wasSuccessful(): raise SystemExit(1)
    differential()
