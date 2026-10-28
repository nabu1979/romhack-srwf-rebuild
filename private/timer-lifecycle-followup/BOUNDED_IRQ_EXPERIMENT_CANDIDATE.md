# F-only bounded timer2 experiment candidate

2026-10-28 UTC. Design only. No new IRQ, original file modification, emulator operation or RAM export was performed for this note.

## Evidence and limit

Authenticated main executable SHA256 8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d. Dynamic cold boot confirms native VBlank sound at800FA7E8 (v0=1,v1=5,s2=F2000002,s1=44E8), and direct timer1 MODE initialization at80103208 (v0=100,v1=1F801114). Generic IRQ2 hit is CD-ROM registration, not timer2.

Existing disc-index/header-results cover27 root files and detect PS-X EXE headers only for SLPS_017.27 and added SRWFMOD.EXE. That does not classify packed/raw executable overlays inside archives. Existing saved title/battle IRQ callback tables and main-image direct-call census are useful bounded evidence, not complete timer2 ownership provenance. No available archive contract closes that gap. Do not keep investigating every unknown as a prerequisite to a reversible emulator experiment; also do not label the gap closed.

## Feasible finite experiment, distinct from borrow/restore production

Use an isolated diagnostic build and a fresh emulator cold boot, not a restored old state. Leave accepted v007 and original inputs unchanged. Limit the run to title -> first automatic battle demo -> return to title. Do not enter a save operation or carry this experimental machine state forward. End by fully shutting down the emulated machine and cold booting the accepted baseline. This avoids claiming restoration of an unknown preexisting MODE/COUNT phase; it is not an in-session restore implementation.

First stage: counter/heartbeat-only IRQ callback, no SPU writes or source-player advancement. Validate that the timer connection itself returns, has bounded execution and leaves native audio/game transitions intact before adding owned-only music commits. Keep custom music scheduling disabled for this stage. A title/demo result is not an acceptance of all F music or user-controlled battles.

Candidate arm boundary: after verified native VBlank sound initialization returns at80053FEC, with expected hook/preimages and native callback identity checked. Require IRQ6 callback empty and mask6 disabled at acquisition as immediate conflict guards, not proof of lifetime vacancy. Reject if these checks fail. Establish an explicit diagnostic initial timer2 configuration for this new emulator run; do not pretend to know or save the prior MODE. A normal existing owner discovered by guards aborts the trial.

Candidate invalidation points: native sound configuration decision800FA7E8 entering nonVBlank route before800FA80C; sound-stop entry800F7698; command/reset entry8006A234; teardown entry800674B8; external generic registrar80102F68 when a0=6; counter config8010F73C/reset8010F874 when low16(a0)=2. Own writes must be distinguishable by owner generation/internal-call flag. Unknown or stale generation fails closed. These guards cover identified main-code routes, not arbitrary direct overlay writes.

## Acceptance before an IRQ diagnostic build

1. Owner-generation model: unknown/foreign owner reject without writes; repeated acquire rejects; own operation is not mistaken for foreign takeover; native takeover invalidates exactly once; stale release cannot overwrite new native state; stop/reset/teardown cannot rearm.
2. Linked instruction model: actual callback path preserves required GPR/HI/LO/SP and returns through native IRQ dispatcher; no forbidden MODE read; no global Flush; no SPU writes in heartbeat stage; no allocation or console I/O; bounded instruction count and nested-entry rejection.
3. IRQ lifecycle model: registrar software mask/BIOS counter-clear effects are represented; only IRQ6 mask can change; foreign IRQ pending/mask/callback state is preserved; setup/stop do not restore an old whole I_MASK. Pending-IRQ behavior must be checked against the actual emulator/hardware contract, not guessed.
4. Artifact checks: preimage/loader validation; baseline resident prefix unchanged except separately enumerated instrumentation hooks; diagnostic identity distinct from accepted media; cold-restart rollback available.

## Bounded runtime acceptance

Run the accepted baseline and diagnostic through the same title/first-demo/return sequence. Require a positive heartbeat/tick count and bounded maximum callback duration, no unexpected owner/config/reset event, no late callback after stop, no emulator exception/hang, native video/audio and transition completion. Stop immediately on guard failure or unexpected lifecycle; record exact reason. Do not retry by weakening guards. Host capture permits local video/audio verification without asking the user for another audition.

Success permits only the next isolated owned-commit trial, not production enablement. Failure identifies a finite next issue. A native lifecycle event that ends the experiment before demo completion is an inconclusive coverage result, not permission to bypass release.

## Requirement distinction

No new user-facing musical behavior is chosen here. Cold-boot disposable diagnostic and baseline rollback are experimental means; parent must reconcile actual execution permissions before build/run. If an in-session seamless restore or general gameplay deployment is required, that is a stronger requirement and needs proven configuration/lifecycle ownership rather than this experiment's cold-restart boundary.

Earlier LAYER_IRQ_BOUNDARY.md mentions timer MODE snapshots. That older proposal is not followed: MODE read-clear restriction remains in force.

## 23:05 UTC concrete gate reduction

See `IRQ_REGISTRAR_STATIC.md` and sibling `../timer-heartbeat-prototype/README.md`.

- Authenticated native dispatcher acknowledges I_STAT before callback; the proposed heartbeat performs no additional acknowledge, MODE read, SPU operation or BIOS call. Its unlinked instruction model passes192 cases (160 bytes, maximum40 instructions,16 stack bytes). Native dispatch must still demonstrably exit; bounded callback does not prevent a retrigger storm.
- The real registrar temporarily writes full I_MASK=0, then restores captured foreign bits plus the IRQ6 change. Its4096 modeled mask transitions preserve final foreign bits under an explicitly stubbed BIOS. Therefore replace the ambiguous 'only IRQ6 mask can change' requirement with: no foreign final-mask change, no concurrent writer during this native critical interval, and no invented bit-write alternative. Temporary foreign masking is part of native API semantics, not hidden from acceptance.
- Reuse accepted `driver/srwf_psf_critical.S` rather than invent a new interrupt API. It checks SR bits0x401, calls EnterCriticalSection only when both set, and corresponding caller exits only for return1. This avoids reentering the BIOS syscall from an already-masked callback. Selected-BIOS syscall/C0 semantics remain to be checked, not inferred from unit stubs.
- No in-session rearm in stage1. A lifecycle stop clears enable and invalidates generation permanently until full machine shutdown. A generation RAM comparison cannot distinguish every old hardware interrupt after a same-address rearm; this scope deliberately does not need that stronger property.

The four finite installation gates are now: selected BIOS C0/0A and critical return contract; allocated hook/code/state validation; one-shot arm/terminal-stop implementation; parent execution authorization. Once those pass, perform the bounded route, rather than extending static overlay research indefinitely. None of these additions is a runtime PASS or a new IRQ activation.
