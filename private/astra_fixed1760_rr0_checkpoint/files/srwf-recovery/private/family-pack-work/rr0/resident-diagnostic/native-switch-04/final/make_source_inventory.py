"""Explicit own-source/hash-only supplement, not publication approval."""
from pathlib import Path
import hashlib,json
F=Path(__file__).resolve().parent;P=F.parent.parent
paths=[
 'native-switch-04/CAUSAL_BOUNDARY.md',
 'native-switch-04/final/src/rr0_main_pump.c',
 'native-switch-04/final/src/rr0_main_probe.h',
 'native-switch-04/final/build_probe.py',
 'native-switch-04/final/counter_map_probe.py',
 'native-switch-04/final/prepare_media_probe.py',
 'native-switch-04/final/write_protocol.py',
 'native-switch-04/final/make_source_inventory.py',
 'native-switch-04/final/object-delta.json',
 'native-switch-04/final/counter-map/counter_offsets.c',
 'native-switch-04/final/counter-map/counter-addresses.json',
 'native-switch-04/final/tests/probe_scalar.py',
 'native-switch-04/final/qualification-summary.json',
 'native-switch-04/final/INDEPENDENT_REVIEW.md',
 'native-switch-04/final/DIAGNOSTIC_PROTOCOL_DELTA.md',
 'native-switch-04/final/DURABLE_STATUS.md',
 'media-05/test_loader_exact.py',
 'media-05/loader-tests.json',
 'media-05/NORMAL_BOOT_PROTOCOL.md',
 'media-05/counter-addresses.json',
 'media-05/baseline-delta-summary.json',
 'media-05/verification-summary.json',
]
rows=[]
for rel in paths:
 x=P/rel;data=x.read_bytes();rows.append(dict(path=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
r=dict(status='OWN_SOURCE_HASH_ONLY_MEDIA05_DIAGNOSTIC_SUPPLEMENT_NOT_PUBLICATION_APPROVAL',base=str(P),count=len(rows),files=rows,excluded=['Original game/BIOS/ROM assets and original index preimage bytes','Full preparation/emission JSON include original640-byte preimages: PRIVATE','BIN/CUE/ELF/objects/caches, BGM/VH/VB/assets, audio/state/live RAM/raw logs/traces','All screenshot PNGs and actual GUI results, which remain private and separate','Rejected draft probes/builds; parent frozen105-file approval batch unchanged'],limits=['Root authorized one private media05 only; no repository/publication/upload approval inferred','Full65 long coldinit not repeated; exact common-object identity plus compact execution only','No causal No17 fix, runtime WCET/audio/production claim'])
(F/'SOURCE_ONLY_MANIFEST.json').write_text(json.dumps(r,indent=2)+'\n');print(len(rows),hashlib.sha256((F/'SOURCE_ONLY_MANIFEST.json').read_bytes()).hexdigest())
