"""Explicit new source/hash/count inventory only; not publication approval.
No ROM/BIOS/score/profile/sample/state/media bytes are copied or embedded.
"""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;P=D.parent
names='''failure-01/DURABLE_STATUS.md
failure-01/ENVX_CAUSE_REVIEW.md
failure-01/ENVX_CAUSE_REPORT.json
failure-01/actual-failure-counters.json
failure-01/build_envx_fix.py
failure-01/prepare_media_envx.py
failure-01/counter_map_envx.py
failure-01/causal-summary.json
failure-01/object-delta.json
failure-01/same-code-objects.json
failure-01/preservation-report.json
failure-01/make_source_inventory.py
failure-01/src/rr0_native_adapter.c
failure-01/host-tests/run.py
failure-01/host-tests/run_frozen.py
failure-01/host-tests/test_adapter.c
failure-01/host-tests/reproduce_frozen.c
failure-01/host-tests/report.json
failure-01/host-tests/sanitizer-report.json
failure-01/host-tests/frozen-report.json
failure-01/host-tests/frozen-sanitizer-report.json
failure-01/lifetime-review/test_native_envx_snapshot.py
failure-01/lifetime-review/test_readonly_release_snapshot.c
failure-01/lifetime-review/test_generic_envx_candidate.c
failure-01/lifetime-review/native-envx-results.json
failure-01/lifetime-review/candidate-matrix-normal.json
failure-01/lifetime-review/candidate-matrix-sanitized.json
failure-01/counter-map/counter-addresses.json
failure-diagnosis/diagnose.py
failure-diagnosis/extended.py
failure-diagnosis/fixed-envx/regressions.json
media-02/test_loader_exact.py
media-02/loader-tests.json
media-02/counter-addresses.json
media-02/NORMAL_BOOT_PROTOCOL.md
media-02/verification-summary.json
media-02/baseline-delta-summary.json'''.splitlines()
files={}
for n in names:
 p=P/n;assert p.is_file(),n;files[n]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
r=dict(status='EXPLICIT_NEW_SOURCE_HASH_COUNT_INVENTORY_NOT_SAVE_OR_PUBLICATION_APPROVAL',requires_frozen_parent_inventory=True,corrected_resident_sha256='98426cc26850d3aa252edc83ef388bf6c89eab2777d0240277e08b4ae688f3d5',corrected_image_sha256='76094dbf294974149583cda18744c92591f6d52e3bc5bf55ca9b559a243d662c',files=files,excluded=['ROM/BIOS/original raw/cue/assets, generated score/profile/VH/ADPCM','BIN/CUE/ELF/objects/cache/logs and whole runtime/synthetic RAM states','media preparation/emission contracts with original640-byte index preimage','full per-tick synthetic traces; referenced by hash only in causal summary','actual corrected GUI trial results, not owned by this preparation worker'],limits=['Local source-only supplementary inventory, no repository/remote write or save/push approval','Separate frozen105-operation publication candidate unchanged and not expanded','Actual corrected normalboot/audio/full-song qualification remains root/GUI owner'])
(D/'SOURCE_ONLY_MANIFEST.json').write_text(json.dumps(r,indent=2)+'\n');print(len(files),'explicit source/hash/count files')
