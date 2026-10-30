"""Explicit supplemental source/hash/count inventory, not save/publish approval."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;P=D.parent.parent
local='''DURABLE_STATUS.md
build_quiet_fix.py
prepare_media_quiet.py
counter_map_quiet.py
make_source_inventory.py
src/rr0_native_adapter.c
generation-guard/rr0_bank_generations.c
generation-guard/rr0_bank_generations.h
object-delta.json
preservation-report.json
host-tests/run.py
host-tests/test_adapter.c
host-tests/report.json
host-tests/sanitizer-report.json
review/REVIEW.md
review/report.json
review/test_generic.c
review/test_quiet.c
counter-map/counter-addresses.json
tests/README.md
tests/boot.py
tests/quiet_cases.py
tests/ui_fade_completion.py
tests/focused.json
tests/regressions.json
tests/ui-linked-completion.json
tests/ui-original-components.json
tests/test-summary.json'''.splitlines()
other='''stop-failure-02/check_menu_seq_liveness.py
stop-failure-02/menu-se-liveness-summary.json
media-03/test_loader_exact.py
media-03/loader-tests.json
media-03/counter-addresses.json
media-03/NORMAL_BOOT_PROTOCOL.md
media-03/verification-summary.json
media-03/baseline-delta-summary.json'''.splitlines()
names=[str((D/n).relative_to(P))for n in local]+other
files={}
for n in names:
 q=P/n;assert q.is_file(),n;files[n]={'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()}
r=dict(status='EXPLICIT_SUPPLEMENTAL_SOURCE_HASH_COUNT_INVENTORY_NOT_PUBLICATION_APPROVAL',requires_prior_frozen_source=True,source_frozen=True,resident_sha256='71e6e2a210fbc4c85236896b5c55f0c9f97e6488ffc6c676fa29e138fa13e864',media03_sha256='0d6618ae81381cf50129362d620656eed39c475b3e35bb256b04fc9462d0e445',files=files,excluded=['AllROM/BIOS/sourceasset/score/profile/VH/VB/ADPCM bytes andgeneratedarrays','BIN/CUE/ELF/objects/binaries/caches/logs andRAM/state/audio files','Fullper-tick traces andprivateper-sequence inventory','Media preparation/emissioncontracts containingoriginal640-byteindexpreimage','Actualmedia03 GUItrialresults ownedbyroot/GUIworker'],limits=['Localengineeringinventoryonly; no save/repo/remote/uploadapproval','Prior105-operationpublicationcandidateunchanged/notexpanded','OriginalUIStopfadepolicy preserved; actualreplay/nativecuequalification remainsroot/GUIowner'])
(D/'SOURCE_ONLY_MANIFEST.json').write_text(json.dumps(r,indent=2)+'\n');print(len(files),'source/hash/count files')
