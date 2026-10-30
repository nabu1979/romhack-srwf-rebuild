"""Dry compose in memory and execute the exact loader fault model. NO media.

The source baseline remains unchanged; only authored reports are written.
Original/code payload, loader binary and raw preimage words are NOT exported.
"""
from pathlib import Path
import contextlib, hashlib, inspect, json, struct, sys
from build_scout import inputs, DEFAULT_BUILD, sha
from scout_codegen import ROOT, SITES

P=Path(__file__).resolve().parent
N=ROOT/'srwf-recovery/private/native-entry-reconstruction'
sys.path.insert(0,str(N/'loader'))
import test_loader as t

def main():
    original,template,meta,blob,a,hooks,m=inputs()
    baseline=json.loads((DEFAULT_BUILD/'media-preparation.json').read_text())['contract']
    bound=(DEFAULT_BUILD/'FCORE.bound.BIN').read_bytes();assert sha(bound)==baseline['aux_sha256']
    ix=baseline['index_block'];off=ix['source']-baseline['aux_base']
    assert bound[:off]==template[:off]and bound[off+640:]==template[off+640:]
    aux=bound+blob+bytes(m['end']-m['base']-len(blob))
    assert aux[:len(bound)]==bound
    patches=[p for p in baseline['patches']if p[0]!=0x800671b0]+m['patches']
    c=t.l.make_contract(original,aux,patches,init_entry=baseline['init_entry'],
        code_ranges=baseline['code_ranges']+[[m['base'],m['base']+len(blob)]],
        zero_ranges=baseline['zero_ranges']+[[m['state'],m['end']]],
        index_source=ix['source'],index_archive_size=ix['new_archive_size'],archive_policy=baseline['archive_policy'])
    g=t.l.generate(c)
    assert len(c['patches'])==39 and g['code_data_bytes']<=4096
    # A finite linear census of main-image direct transfer targets. It is not
    # evidence about indirect calls, overlays or runtime-generated instructions.
    targets=[];second={pc+4 for pc in SITES.values()}
    for off in range(2048,len(original),4):
        pc=0x80010000+off-2048;w=struct.unpack_from('<I',original,off)[0];op=w>>26
        target=None
        if op in(2,3):target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
        elif op in(1,4,5,6,7):
            d=w&65535;d=d-65536 if d&32768 else d;target=pc+4+4*d
        if target in second:targets.append(dict(source=pc,target=target))
    assert not targets,targets
    def actual_fixture(size,block=True):
        assert size==len(aux)and block
        return original,aux,c,g
    t.fixture=actual_fixture
    src=inspect.getsource(t.run).replace('aux[4096:4736]',"aux[c['index_block']['source']-c['aux_base']:c['index_block']['source']-c['aux_base']+640]")
    assert src!=inspect.getsource(t.run)
    exec(compile(src,'<exact-scout-composition>','exec'),t.__dict__)
    faults=['none','missing_aux','first_short','short_aux','corrupt_aux','second_corrupt','last_corrupt',
        'short_body','bad_header','corrupt_body','two_mib','copy_corruption','last_preimage',
        'bad_index_before','init_failure','init_index_corrupt','init_scalar_corrupt','init_source_corrupt']
    rows=[]
    with (P/'composition-test.log').open('w')as log,contextlib.redirect_stdout(log):
        for fault in faults:rows.append(t.run(len(aux),fault));print(fault,flush=True)
        rows.append(t.run(len(aux),irq_initial=0))
    report=dict(status='PASS_DRY_EXACT_COMPOSED_LOADER_INSTRUCTION_MODEL',cases=rows,
        resident_bytes=len(aux),resident_sha256=sha(aux),baseline_bound_sha256=sha(bound),
        scout_sha256=sha(blob),wrapper_sha256=sha(g['exe']),wrapper_code_data_bytes=g['code_data_bytes'],
        scalar_patch_count=len(c['patches']),index_words=160,baseline_prefix_exact=True,
        code_ranges=c['code_ranges'],zero_ranges=c['zero_ranges'],guard_second_word_direct_targets=targets,
        source_sha256={p.name:sha(p.read_bytes())for p in(P/'scout_codegen.py',P/'build_scout.py',P/'validate_composition.py',N/'loader/loader_index.py',N/'loader/test_loader.py')},
        limits=['In-memory composition only: no combined resident/loader/media file saved, no hooks installed.',
                'Exact copy/publication instructions; BIOS I/O, CRC and native init explicitly stubbed.',
                'Direct-target main-image census excludes indirect/overlay/runtime targets.',
                'Actual common resident boot, native workloads, timer and callback stop remain runtime gates.'])
    (P/'composition-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in('status','resident_bytes','scalar_patch_count','wrapper_code_data_bytes','resident_sha256')},indent=2))

if __name__=='__main__':main()
