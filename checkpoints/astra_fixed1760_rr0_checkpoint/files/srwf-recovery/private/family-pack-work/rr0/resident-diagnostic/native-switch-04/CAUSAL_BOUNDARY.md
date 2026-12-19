# Media04 native-cue transition: bounded causal boundary

Private scratch only. Initial source-only diagnosis had no media/GUI retry; root
later separately authorized one diagnostic-only media05. No production adoption.

## Actual evidence preserved

Frozen media04 core 09a9fa1f…dda039, BIN a497ac16…9fba4, produced successful
No16 real RR0, ONE native fade and same No16 re-Play (new generation/session 2,
MAIN closed/unpinned 1, +1019 source updates, errors 0). ONE Next No17 Play then timed
out with owned sequence closed/deferred bank held. Neither safe native free nor No17
playback was established. Report: `../media-04/NORMAL_BOOT_RESULT.md`.

Final reported fields exclude genericpending/nativebusy gates: RBG pending 0,
native busy 1, RRD seq_closed 1/deferred 1/closed 0/fault 0, pin 1/errors 0/unknown 0;
MAIN frames/pending/blocked continued but ready stayed 1. Dirty 0 is REPORTED, not
visually reverified: GUI worker could not recover exact original screenshot or
row bytes/address provenance after closure. Only slot 0 flag word 00010000 was
observed; other 23 flags were not inspected. No reopening/retry was requested.
Cumulative ready does not prove the current predicate at a later IRQ boundary.

## Source and independent negative finding

`rrd_bind` calls `rra_init`, which volatile-zeroes the entire adapter. The normal
production caller commits before track: commit sets dirty and clears superseded
flags; generic force sets dirty; tracked force retains already-set dirty. Natural
release and both quiet completions clear dirty together with their tracked or
force flag. No valid normal path to dirty 0 + surviving flag was found. Track API
alone does not establish this invariant, but the linked production caller does.
Cleared force with remaining koff_consumed 1 is expected and not a readiness gate.
This is source-level reasoning under the existing native exclusion, not proof
against unseen writes, an atomic snapshot or an explanation of the real timeout.
Independent Terra reviewer reached the same bounded negative finding.

## Next diagnostic, NOT a behavioral fix

NEW `final/src/rr0_main_pump.c` keeps original09a service order and dispatch/free
predicates unchanged. It only captures own scalar diagnostics under the already
held native exclusion, without extra MMIO, timer/stamp, Flush, musical callback,
allocation or register/voice write. Extra instructions can change timing; no
WCET or physical-time noninterference claim.

Two own 64-byte records expose all 24 tracked/force masks, dirty, computed ready
and exact prerequisite reason bits, current held/Close state, generation, generic
pending/nativebusy, errors and release counters. Latest updates each pre/post;
last_blocked captures ONLY the actual pre-MAIN blocked branch. A reader must
validate phase tag AND equal even sequence before/after. Zero data is not a
published capture; odd means debugger interruption during publication. No field
is used to grant bank free or bypass ownership.

Compact final core f3d8a28828ea4be7cc60d3cb4886e8e2ffdd02cfa1ab1f7e6c3f051289a58258,
235520 bytes. Full 4069376 bytes, 126832 bytes expansion headroom. Only MAIN C object
changed from 09a; 43 compact/full common code objects identical. See final/object-
delta.json. Exact loader/sector verification passed after the source-only tests. Root separately authorized one media05 after terminal tests; its verified hash
and limits are recorded in ../media-05/verification-summary.json. No GUI here.
