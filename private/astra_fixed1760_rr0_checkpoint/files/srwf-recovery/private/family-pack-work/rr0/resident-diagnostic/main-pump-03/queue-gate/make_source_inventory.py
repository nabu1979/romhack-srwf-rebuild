"""Explicit source/hash/count supplement; no save/repository/upload approval."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;P=D.parent.parent
local='''DURABLE_STATUS.md
src/rr0_main_pump.c
src/rr0_main_pump.S
build_main_gate.py
plan_hooks_gate.py
prepare_media_main.py
write_protocol.py
counter_map_main.py
make_source_inventory.py
object-delta.json
counter-map/counter-addresses.json
tests/README.md
tests/boot.py
tests/queue_cases.py
tests/queue-gate.json
tests/quiet18/focused.json
tests/quiet18/regressions.json
tests/quiet18/ui-linked-completion.json'''.splitlines()
other='''main-pump-03/src/rr0_main_pump.c
main-pump-03/src/rr0_main_pump.S
main-pump-03/build_main_pump.py
main-pump-03/tests/test_main_pump.py
main-pump-03/tests/active_abi.py
main-pump-03/tests/regressions.py
main-pump-03/tests/old71/main-pump.json
main-pump-03/tests/new/main-pump.json
main-pump-03/tests/new/idle-equivalence.json
main-pump-03/tests/new/active-equivalence.json
main-pump-03/review/queue-equivalence/idle-equivalence.json
main-pump-03/review/queue-equivalence/active-equivalence.json
media-03/NORMAL_BOOT_PROTOCOL_CORRECTED.md
media-03/PROTOCOL_ERRATUM_FLAGS20.md
media-03/protocol-flags20-correction.json
media-04/test_loader_exact.py
media-04/loader-tests.json
media-04/counter-addresses.json
media-04/NORMAL_BOOT_PROTOCOL.md
media-04/verification-summary.json
media-04/baseline-delta-summary.json'''.splitlines()
files={}
for n in [str((D/x).relative_to(P))for x in local]+other:
 q=P/n;assert q.is_file(),n;files[n]={'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()}
r=dict(status='EXPLICIT_NEW_MAIN_GATE_SOURCE_HASH_COUNT_INVENTORY_NOT_PUBLICATION_APPROVAL',source_frozen=True,requires_prior_source_inventories=True,resident_sha256='09a9fa1f75e140ba187ec7dd025fb78f2682120caf32ba8befb899e9e1dda039',media04_sha256='a497ac167609702f5d354978a33beaeb863c834104b57e1d3d5e0d2a52f9fba4',files=files,excluded=['ROM/BIOS/sourceassets/generatedscore/profile/VH/VB/ADPCM bytes/arrays','BIN/CUE/ELF/objects/caches/logs/RAM/state/audio files','Fullper-tick traces/privateper-sequence metadata','Preparation/emissioncontracts withoriginal640-byteindexpreimage','Actualmedia04GUIresults root/GUI-owned'],limits=['No repo/remote/upload/saveapproval; separatefrozen105publicationbatchnotexpanded','Sourceguards/musical44oldobjectsunchanged; Mainpump/backpressurequalifiedinmodels','ActualsameNo16replay/nativeNo17lifecycleacceptanceawaitsrootGUI'])
(D/'SOURCE_ONLY_MANIFEST.json').write_text(json.dumps(r,indent=2)+'\n');print(len(files),'explicit source/hash/count files')
