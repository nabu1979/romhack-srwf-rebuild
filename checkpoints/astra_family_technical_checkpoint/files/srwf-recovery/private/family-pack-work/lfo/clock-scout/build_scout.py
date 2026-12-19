"""Build only an authored append blob and provenance, never media or hooks."""
from pathlib import Path
import argparse, hashlib, json, struct
from scout_codegen import ROOT, SITES, STATE_BYTES, generate, PROVENANCE

P=Path(__file__).resolve().parent
DEFAULT_BUILD=P.parents[1]/'build-01'
ORIGINAL=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
ORIGINAL_SHA='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
sha=lambda b:hashlib.sha256(b).hexdigest()

def inputs(build=DEFAULT_BUILD):
    original=ORIGINAL.read_bytes();assert sha(original)==ORIGINAL_SHA
    meta=json.loads((build/'build.json').read_text());core=(build/'FCORE.BIN').read_bytes()
    assert len(core)==meta['resident_bytes'] and sha(core)==meta['resident_sha256']
    word=lambda pc:struct.unpack_from('<I',original,pc-0x80010000+2048)[0]
    hooks={n:{'pc':pc,'words':[word(pc),word(pc+4)]}for n,pc in SITES.items()}
    # Read the actual current contract; do not use historical v007 geometry.
    contract=json.loads((build/'media-preparation.json').read_text())['contract']
    old_sites={p[0]for p in contract['patches']}
    new_sites={0x80053fe4,*[pc+i for pc in SITES.values()for i in(0,4)]}
    assert not old_sites & new_sites, 'must compose a colliding baseline hook, never overwrite it'
    assert word(0x80053fe4)==0x0c000000|((0x800fa8b8>>2)&0x3ffffff)
    assert word(0x80053fe8)==0
    # 16KiB isolated append reservation, 15KiB code + 1KiB diagnostics/zero tail.
    base=0x80200000+len(core);state=base+0x3c00;end=base+0x4000
    assert end<=0x80800000 and end-0x80200000<=530160
    enter=meta['symbols']['srwf_psf_enter_critical']
    assert any(lo<=enter<hi for lo,hi in meta['code_ranges'])
    # Native registrar wrapper and original dispatcher immutable entry evidence.
    fingerprints=[(pc,word(pc))for pc in(0x80102b5c,0x80102b60,0x80102b6c,
                   0x80102d98,0x80102d9c,0x80102e58,0x80102e6c)]
    blob,a=generate(base=base,state=state,enter=enter,hooks=hooks,fingerprints=fingerprints)
    patches=[(0x80053fe4,word(0x80053fe4),0x0c000000|((a.labels['start_wrapper']>>2)&0x3ffffff))]
    for n,h in hooks.items():
        patches.extend([(h['pc'],h['words'][0],0x08000000|((a.labels[n]>>2)&0x3ffffff)),
                        (h['pc']+4,h['words'][1],0)])
    assert len(contract['patches'])+len(patches)<=40
    manifest=dict(status='UNINSTALLED_SCOUT_APPEND_ONLY',baseline_build=str(build),
        original_sha256=ORIGINAL_SHA,baseline_sha256=sha(core),baseline_bytes=len(core),
        original_path=str(ORIGINAL),baseline_contract_sha256=sha((build/'media-preparation.json').read_bytes()),
        base=base,state=state,end=end,code_bytes=len(blob),append_reservation_bytes=end-base,
        state_bytes=STATE_BYTES,composed_resident_bytes=end-0x80200000,
        capacity_limit_bytes=530160,enter_critical=enter,scout_sha256=sha(blob),
        symbols=a.labels,patches=patches,baseline_patch_count=len(contract['patches']),
        prospective_patch_count=len(contract['patches'])+len(patches),
        baseline_prefix_preserved=True,hook_preimage_sha256={n:sha(original[h['pc']-0x80010000+2048:h['pc']-0x80010000+2056])for n,h in hooks.items()},
        native_function_sha256={hex(lo):sha(original[lo-0x80010000+2048:hi-0x80010000+2048])for lo,hi in
            ((0x80102b5c,0x80102b8c),(0x80102cc0,0x80102d98),(0x80102d98,0x80102f68),
             (0x80102f68,0x801030b0),(0x801030b0,0x80103150),(0x80103150,0x801031bc))},
        limits=['No media, loader, combined resident or original hook bytes emitted/changed.',
                'Append fits parent530160B envelope; actual future loader generation still required.',
                'Runtime hooks and native context not exercised; no latency or phase measurement.',
                'Original native words present only in private generated provenance, not authored-source manifest.'])
    return original,core,meta,blob,a,hooks,manifest

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,default=DEFAULT_BUILD)
    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    *_,blob,a,hooks,m=inputs(args.baseline)
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'SCOUT.BIN').write_bytes(blob)
    (args.out/'build.json').write_text(json.dumps(m,indent=2)+'\n')
    (args.out/'scout.asm').write_text('\n'.join(f"{r['pc']:08x} {r['word']:08x} {r['asm']}"for r in a.rows)+'\n')
    print(json.dumps({k:m[k]for k in('status','code_bytes','baseline_bytes','composed_resident_bytes','prospective_patch_count')},indent=2))

if __name__=='__main__':main()
