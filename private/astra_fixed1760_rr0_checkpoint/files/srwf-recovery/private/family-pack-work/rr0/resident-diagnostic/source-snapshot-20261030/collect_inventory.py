"""Read-only pinned SOURCE inventory collector; only writes inventory.json here.
Does not run any source/test/emitter, copy assets, access GUI, or publish.
"""
from pathlib import Path
import collections,hashlib,json,re
S=Path(__file__).resolve().parent
D=S.parent
MANIFEST_PINS={'SOURCE_ONLY_MANIFEST.json': '3dbe46c1c3ae06402afbb60e9c5d25b90d7d29eaadf5339be8e44b94a286794c', 'failure-01/SOURCE_ONLY_MANIFEST.json': '12ed6e526c405810dddf7556c342ffb231fc1342e2141fcb03e4dc62d37ab962', 'failure-diagnosis/SOURCE_ONLY_MANIFEST.json': '4444f95d5fd185c72708292306bf572ba223829a923187f5334cd92cb553e77d', 'main-pump-03/queue-gate/SOURCE_ONLY_MANIFEST.json': '9e0f59d4c009677a814ebbfa8f72cdf83ac34e68bacbeac9aa0ed161b2b72080', 'main-pump-03/queue-gate/tests/SOURCE_ONLY_MANIFEST.json': 'a474a0cc3935468f5665d9d3405161f06eedf91d63f915c2c5253621b19e9645', 'main-pump-03/tests/SOURCE_ONLY_MANIFEST.json': 'a8b3260329dfa0a64d135f67d45c4d35ae66d6e33a9342fc14986090b52548a2', 'native-switch-04/final/SOURCE_ONLY_MANIFEST.json': '5f36582125bfbfa4047e604cf351907032fab74ec799bf747f8db9039b703c71', 'native-switch-04/tests/SOURCE_ONLY_MANIFEST.json': '7225dce3028dc38a2c757cd394f5acfd52c7aa34887a6121169d14d51702907a', 'run-domain/SOURCE_ONLY_MANIFEST.json': '343bcface5a3f41c35db0ec7633c8f4bec165ddfff1089644b6f57dac7220d5e', 'stop-failure-02/SOURCE_ONLY_MANIFEST.json': 'cab6023f51168ae50d537063f5476e06d3a245e6dfe46037c12666bc19b8f454', 'stop-failure-02/quiet-fix/SOURCE_ONLY_MANIFEST.json': '9170f2bb9d838c0af79e78433366e3b57dee05c5ce285c1433c6920c72a73eb4', 'stop-failure-02/quiet-fix/tests/SOURCE_ONLY_MANIFEST.json': 'f7f6b1ad282c1d7c365afc5e3c15e79178eaf233a6a5715729cd6df64a20f7e4', 'tests/SOURCE_ONLY_MANIFEST.json': '64c58f05a19bee3a2b5ecbeee3e2bb98b20e8fb55090435ac48ef70e47358926'}
ADDITION_PINS={'media-01/NORMAL_BOOT_FAILURE_RESULT.md': {'bytes': 3006, 'sha256': '57a1c33859b067f2e5e0a1d844b260e25945e6a5e9e9afae08d9edee7669e8e3'}, 'media-02/NORMAL_BOOT_RESULT.md': {'bytes': 3505, 'sha256': 'd191f6218e2bcc9399063b2bd98c88592d920f093f35e6e08a8cc63f24da381b'}, 'media-03/NORMAL_BOOT_RESULT.md': {'bytes': 3796, 'sha256': '1476372d9b068b368ee48df61d78f62dced9db9abd95460352c58b7a101d33b3'}, 'media-04/NORMAL_BOOT_RESULT.md': {'bytes': 3904, 'sha256': '22e3fe4b05072c34e87b3bf73ec24f6acadd94cb547cbae8e3fc7c9b11ecdeee'}, 'media-05/05-no17-outcome.md': {'bytes': 4130, 'sha256': 'f301ef0d6379d9779fe89ee5bfead8845cb2669b9a7bc58f54ce5d0237e9f91a'}, 'current-music-plan/CURRENT_MUSIC_PLAN.md': {'bytes': 11272, 'sha256': 'e3672038299b8a5d0e3fde78d0a8e891c235fee14199c3101bba9b1aed378165'}, 'current-music-plan/census.py': {'bytes': 4061, 'sha256': 'b0112486e61af254ff7dd695dbfffecf9432710aa0b0c8b9c67d771344fa031b'}, 'current-music-plan/census.json': {'bytes': 58409, 'sha256': '5298f41919edec35d629d412f925787ab7532190ee7542f153168e901614b4d2'}, 'current-music-plan/MUSIC_STATUS.remote.md': {'bytes': 4382, 'sha256': 'd806ba2217836c03e9fee5540a30a024d88e5562731b943a5ba897fe6e0761d6'}, 'current-music-plan/remote-provenance.json': {'bytes': 457, 'sha256': 'c5b95374ba395110cf509b4610390862d444cb97583b89ff7e96a653e6fc86e4'}, 'current-music-plan/conditional-effects-review.md': {'bytes': 4471, 'sha256': '562f48433b2b24dcabc309198868db192965e68cf5ee0da2d5e8a46480b1cc11'}, 'current-music-plan/INDEPENDENT_PLAN_REVIEW.md': {'bytes': 1484, 'sha256': '5188aef89bb10210d08bc23301204a032a4f5adc8b4b8b3919e466b989594f8f'}}
PRIVATE_DECODE_PINS={'media-05/01-independent-probe-decode.md': {'bytes': 2350, 'sha256': '2f93308829663de3ce3a49ceeef3bd3c5ed4609cf1dcbd533d6c6578b4da847c'}, 'media-05/01-initial-decode.md': {'bytes': 1840, 'sha256': 'f9c78bc871ddbe94c31bc22ee312c2e9c431da95cb42c0fd19260725043b37d6'}, 'media-05/02-fade-decode.md': {'bytes': 1693, 'sha256': '86126dfacaa7cb45a6d63cb7c5af910a18eb90e2528d43b3f032df91611dfcdb'}, 'media-05/03-replay-decode.md': {'bytes': 1672, 'sha256': 'd11ad776136ff4855f2a849e06dc09724856b089a5ebc04f3bf66ff6476fa9e0'}, 'media-05/03b-progress-decode.md': {'bytes': 1564, 'sha256': 'a91f3f7648f23ee2f996ce777f2ea2b5d8aa3bc284c2cc7c2f3cd99884ccce76'}, 'media-05/04-pre-request-decode.md': {'bytes': 1619, 'sha256': '5399065c549f7cd0f2c20491b382fd2ae13f40a9332398a4abd55383d52e6b53'}, 'media-05/04f-independent-decode.md': {'bytes': 2770, 'sha256': '9def4e0e9cb628c9a32be2b92dec7530f30e5906c7d47148cbb96d9c9d2a108f'}, 'media-05/04f-resume-check-decode.md': {'bytes': 2849, 'sha256': 'b3952890e7a76610ad45953c2392c5f8d23da8db0b1737f9dbba183389af5e52'}, 'media-05/05-no17-independent-decode.md': {'bytes': 3311, 'sha256': '2422fcea63be57d01561f441e5bd5e33bd4c7c5aa79a943199f32e01061a0e79'}, 'media-05/05-no17-own-scalar-decode.md': {'bytes': 2172, 'sha256': '916356ccaa2e8998a487a5efc4b8e93c704f53afa08ebfbd0fc92b5dc33fd4d2'}, 'media-05/05b-independent-decode.md': {'bytes': 2856, 'sha256': 'bd23be822707df6f17bf63c43b4042ff287fb53f3fdd9785f8790c4cc9a04ff7'}, 'media-05/05b-progress-scalar-decode.md': {'bytes': 1136, 'sha256': 'cfab5527af7cebb15a34285a8ab3b6dd2effb090558eedf5afa18e4806ba5ec6'}, 'media-05/PROBE_DECODE_CORRECTION.md': {'bytes': 1198, 'sha256': 'f0c3c16d92fccc18697c78b504f277919ca9016fee2cc81e7c7b0156241ce6a5'}}

RAW_FILTER = {
    'failure-diagnosis/diagnosis.json': 'per-tick and instruction/IO trace report',
    'stop-failure-02/owner33-report.json': 'serial reallocation episode/transition trace report',
    'stop-failure-02/reuse-report.json': 'serial reallocation episode/transition trace report',
    'native-switch-04/report.json': 'gen2 boundary/all-slot runtime trace; safe conclusions remain in README/probe qualification',
    'stop-failure-02/handoff-review/menu-bank-closure.json': 'detailed source-derived per-sample address/length table; summary/source retained',
}
ALLOWED_SUFFIXES={'.c','.h','.S','.py','.md','.json'}
FORBIDDEN_COMPONENTS={'generated','__pycache__','cache','cache-*'}
def digest(data):return hashlib.sha256(data).hexdigest()
def info(path):
    data=path.read_bytes()
    assert b'\x00' not in data,('embedded NUL',path)
    data.decode('utf-8')
    return dict(bytes=len(data),sha256=digest(data))
def checked(path,expected):
    assert path.is_file() and not path.is_symlink(),('not regular source',path)
    assert info(path)==expected,('identity drift',str(path.relative_to(D)))
def rel(path):return str(path.relative_to(D))
def permitted(path):
    assert path.is_relative_to(D),('outside source root',path)
    q=path.relative_to(D)
    assert path.suffix in ALLOWED_SUFFIXES,('forbidden suffix',q)
    assert not any(x in FORBIDDEN_COMPONENTS or x.startswith(('build-','cache-')) for x in q.parts),('forbidden directory',q)
    assert path.name not in {'preparation.json','emission.json','build.json','hook-plan.json'},('private full contract',q)
    assert not re.search(r'(?:[0-9a-fA-F]{2}\s){12,}[0-9a-fA-F]{2}|[0-9a-fA-F]{128,}',path.read_text()),('raw long byte sequence',q)

claims=0;verified={};manifest_rows=[];ambiguous=[]
for name,expected_hash in sorted(MANIFEST_PINS.items()):
    manifest=D/name
    assert digest(manifest.read_bytes())==expected_hash,('input manifest drift',name)
    doc=json.loads(manifest.read_text());rows=doc['files']
    rows=list(rows.items()) if isinstance(rows,dict) else [(r['path'],r) for r in rows]
    matched=[]
    for original_name,entry in rows:
        claims+=1;expected={k:entry[k] for k in ('bytes','sha256')}
        candidates=set()
        for base in (D,manifest.parent,manifest.parent.parent):
            candidate=(base/original_name).resolve()
            if candidate.is_relative_to(D) and candidate.is_file():candidates.add(candidate)
        matches=[p for p in candidates if p.stat().st_size==expected['bytes'] and digest(p.read_bytes())==expected['sha256']]
        assert len(matches)==1,('missing/drift/nonunique claim',name,original_name)
        p=matches[0];checked(p,expected);n=rel(p);matched.append(n)
        if len(candidates)>1:ambiguous.append(dict(manifest=name,original_path=original_name,resolved_path=n,method='unique pinned SHA256 and byte count'))
        if n not in verified:verified[n]=dict(**expected,provenance=[])
        assert {k:verified[n][k] for k in ('bytes','sha256')}==expected
        verified[n]['provenance'].append(name)
    manifest_rows.append(dict(path=name,**info(manifest),claims=len(rows),all_claims_verified=True))

selected={};excluded=[]
for n,entry in sorted(verified.items()):
    reason=RAW_FILTER.get(n)
    if Path(n).name=='dynamic-envx.json':reason='per-tick and instruction/IO trace report'
    if reason:
        raw=json.loads((D/n).read_text())
        # Status and container counts only; never copy trace elements or raw values.
        summary={'status':raw.get('status','UNSPECIFIED')}
        for key in ('ticks','trace','episodes','transitions','cases'):
            if isinstance(raw.get(key),list):summary[key+'_count']=len(raw[key])
        excluded.append(dict(path=n,**entry,reason=reason,safe_metadata_only=summary));continue
    permitted(D/n);selected[n]=dict(**entry,category='existing_manifest_source_or_safe_report')
for n,entry in sorted(ADDITION_PINS.items()):
    checked(D/n,entry);permitted(D/n)
    assert n not in selected
    selected[n]=dict(**entry,provenance=['explicit_parent_reviewed_addition'],category='terminal_outcome' if n.startswith('media-') else 'current_music_plan')
for n,expected in sorted(PRIVATE_DECODE_PINS.items()):checked(D/n,expected)
# The two human-readable summaries and this collector are source-safe supporting
# material, not assertions that these files belonged to the frozen historical sets.
supporting={}
for filename in ('gui-summary.md','hygiene.md',Path(__file__).name):
    p=S/filename;permitted(p);supporting[rel(p)]=dict(**info(p),provenance=['new_snapshot_supporting_material'],category='snapshot_support')
existing_source_count=len(selected)
all_files={**selected,**supporting}
file_set=''.join(f"{entry['sha256']}  {n}\n" for n,entry in sorted(all_files.items())).encode()
by_category=collections.Counter(x['category'] for x in all_files.values())
by_suffix=collections.Counter(Path(n).suffix for n in all_files)
report=dict(
    status='PASS_SOURCE_ONLY_PINNED_INVENTORY_ZERO_DRIFT_NOT_PUBLICATION_OR_STANDALONE_RESTORE',
    collected_utc='2026-10-30',
    resident_diagnostic_root=str(D),
    file_paths_relative_to='resident_diagnostic_root',
    source_manifest_count=len(manifest_rows),verified_manifest_claims=claims,
    unique_manifest_paths=len(verified),duplicate_manifest_claims=claims-len(verified),
    filtered_manifest_candidates=len(excluded),
    accepted_manifest_paths=len(verified)-len(excluded),
    reviewed_addition_count=len(ADDITION_PINS),
    existing_source_file_count=existing_source_count,
    snapshot_supporting_file_count=len(supporting),
    total_allowlisted_files=len(all_files),
    total_allowlisted_bytes=sum(x['bytes'] for x in all_files.values()),
    file_set_digest_algorithm='SHA256 of sorted UTF-8 lines: <sha256><two spaces><root-relative path><LF>',
    file_set_sha256=digest(file_set),
    by_category=dict(sorted(by_category.items())),by_suffix=dict(sorted(by_suffix.items())),
    zero_hash_or_size_drift=True,input_manifests=manifest_rows,
    hash_resolved_ambiguous_paths=ambiguous,
    files=[dict(path=n,**entry) for n,entry in sorted(all_files.items())],
    filtered_candidates=excluded,
    private_decode_provenance_not_allowlisted=[dict(path=n,**entry) for n,entry in sorted(PRIVATE_DECODE_PINS.items())],
    exclusions=[
        'All ROM/BIOS/native executable payloads, generated musical arrays, samples/profiles/bank/index tables',
        'All BIN/CUE/CHD/EXE/ELF/objects/caches/shared libraries, PNG/audio/media/state/RAM/savestates',
        'All full preparation/emission/loader-contract/hook-plan/index preimages and 640-byte original index binding',
        'All raw logs/runtime/instruction/tick/episode traces and raw GUI own-byte decode documents',
        'Any file not positively allowlisted; no recursive directory publication',
    ],
    limits=[
        'Local inventory only; no source copy, repository change, remote publication or Drive upload',
        'Prior pending 105-file approval is not changed or extended by this snapshot',
        'Latest future CHD parts-only delivery instruction does not authorize source publication',
        'Only source/hash/content hygiene checks ran, not software tests, builds, media emission or GUI',
        'Not standalone restore/build verification: authenticated base checkpoints, caller originals and private canonical cache regeneration still required',
        'Historical manifests are checked provenance; filtered outputs are intentionally absent from this stricter allowlist',
        'Historical prepared/NOT_BOOTED status is not a current runtime verdict; read terminal outcome/current plan',
        'Media05 bounded native state/progress is not audible No17/full-song/full65/quality/hardware/WCET/adoption acceptance',
        'No original byte arrays, score/sample streams, media bytes, raw traces or index preimages in this inventory',
        'Inventory JSON itself is the generated index, excluded from its own file-set digest to avoid recursion',
    ],
)
output=S/'inventory.json';output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:report[k] for k in ('status','source_manifest_count','verified_manifest_claims','unique_manifest_paths','filtered_manifest_candidates','accepted_manifest_paths','reviewed_addition_count','existing_source_file_count','snapshot_supporting_file_count','total_allowlisted_files','total_allowlisted_bytes','file_set_sha256')},indent=2))
print('inventory_sha256',digest(output.read_bytes()))
