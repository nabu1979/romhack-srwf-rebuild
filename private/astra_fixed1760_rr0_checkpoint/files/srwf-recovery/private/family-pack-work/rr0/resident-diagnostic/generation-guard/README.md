# Bounded native bank-generation guard

Isolated diagnostic module; no media, GUI, installation or production changes. Parent integration owns authenticated native hook publication, run qualification and all caller routing.

## Interface and integration contract

`rr0_bank_generations.h` is the interface. Bind once at cold resident initialization with the existing SVL context, read-only RAM/MMIO callbacks, existing native exclusion callbacks, qualified CPU-max clock and actual native VAB-close callback.

Publish `rbg_flush_enter/emit/leave` around the exact ordinary native Flush and both original emit calls from cold activation, even when RR0 is not bound. `emit(0, mask)` runs **before** the original KOFF helper and drains prior hardware KON under the shared 4096-poll cap. Forward the original helper exactly once. `emit(1, mask)` records the same Flush's KON. Leave requires both taps, drains actual pending registers, and records consumed OFF with the current physical epoch. Same-Flush OFF and ON have equal serials and cannot authorize Release. No clock qualification is required merely to record consumption.

Feed every non-held-custom assignment's authenticated VAB/physical voice to `rbg_observe_foreign`; uncertain assignments use `rbg_poison_all`. Historical physical membership persists across reassignment. Only actual confirmed bank close clears that allocation generation's history.

Route the RRD-held bank to its existing stricter guard first. Route other loaded native VAB Close requests to `rbg_close_or_defer`. Block new music Play/session replacement while `rbg_pending()` is nonzero. Tail service observes only; MAIN service may call the allocator. The native VAB-open wrapper may pump MAIN service before attempting fresh allocation. No helper exposes an arbitrary history reset.

The clock producer must be armed after native sound initialization and remain subject to the explicit pinned original/core/CPU100/8MiB/normal-writer/no-state-transition contract. Early non-direct Flush calls before any reader history or pending close do not permanently poison the producer; once history exists, an observed mode mismatch is sticky.

## Retirement certificate

For every historical physical reader, require exact consumed OFF later than the latest observed ON, matching current SVL epoch, stopped native record and zero native automatic-update fields, no pending native/hardware KON or KOFF, and IRQ9 disabled. Baseline the qualified clock after those guards. Reassignments, trigger serial changes and metadata changes discard credit. After at least8 conservative fresh samples, repeat the guards and require synchronized ENVX0.

The pinned core's KeyOff leaves an already Off voice Off or moves an active voice to Release; the predrain and strict OFF-after-ON order exclude a later same-sample restart. Key-on delay is at most4 samples. `TickADSR` checks Release's zero target outside the envelope-counter-tick conditional, so even an infinite-rate release that already has volume0 becomes Off once eligible; nonzero infinite release stays held. Thus zero ENVX after this qualified interval is not being confused with an attack-stage zero. This path does not depend on native Stop zeroing pitch.

Actual free occurs only in MAIN under exclusion, with native busy1, valid run stamp, unchanged loaded1/allocation address/header and all reader guards still valid. The native callback runs at most once per pending request. Only verified loaded1→0 and fresh global count decrement retire that bank generation and clear its history. Failed native postconditions retain the pending/poison state without repeated allocator calls. Other bank frees may legitimately change global count, so the decrement is checked against the immediately preceding count, not the request-time count.

## Validation and frozen snapshot

`python generation-guard/run_tests.py` runs 46 host assertion groups, repeats them under ASan/UBSan, and compiles/scans the actual module with the pinned MIPS-I toolchain. All pass. `report.json` contains current source hashes and limits. These tests use synthetic MMIO/clock/free callbacks; actual compact native integration is a separate parent-owned check. No core-cycle/WCET, audio or GUI acceptance is claimed.

Frozen module SHA256: `3b57de3a4750a51acb696e6c0e89b654fe56d0cf728c0509e6661676ac35c066`.
