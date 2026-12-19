# First F timer heartbeat connection gate (not installed)

2026-10-28 UTC. This is the finite preflight for the isolated cold-boot trial, not permission to deploy a new music scheduler. It builds on BOUNDED_IRQ_EXPERIMENT_CANDIDATE.md and IRQ_REGISTRAR_STATIC.md.

## Arm once, at the verified native startup return

After80053FEC is reached from the verified native VBlank path, validate hook preimages/resident identity, allocated disjoint code/state, native initialized flag, callback-table and MMIO-pointer identities. Use the existing accepted critical wrapper; mainline acquisition requires returned1, otherwise reject without writes. Inside the critical interval recheck native VBlank state, callback6=NULL, registered software-mask bit6=0, I_MASK bit6=0, I_STAT bit6=0, and diagnostic state=never armed. Callback/mask emptiness is a collision guard, not a claim that timer2 is globally free.

Only a new disposable emulator instance is eligible. Do not read MODE to snapshot or restore it. Explicitly define this diagnostic timer configuration once its bit/period contract is checked; this changes the trial machine, not accepted media. Registration uses the actual native API with its BIOS auto-ack policy, including temporary full-I_MASK zeroing. Validate slot6 and software/hardware-mask postconditions rather than accepting a null prior-callback result as success. Arrange setup while CPU IRQ is excluded so no callback sees half-initialized state. Any failed postcondition disables the diagnostic and ends this trial; it must not retry with weaker guards.

## Callback

Use the independently tested leaf prototype: enabled==1, matching generation, not inflight; increment a saturating RAM-only tick count. Normal return to native dispatcher. No timer/I_STAT/I_MASK read/write, SPU, BIOS, global Flush, allocation or console I/O in callback. Native dispatcher performs its existing pre-callback acknowledge. Counter saturation is diagnostic overflow, not continued success.

## Terminal disarm

Identified native sound alternate-start/stop/reset/teardown, external IRQ6 registrar, or timer2 config/reset request terminates the lease. Own setup calls must be explicitly distinguished from external calls. Disable callbacks first, invalidate generation, stop timer IRQ production, clear only the pending bit6 using confirmed semantics, and unregister through native API before handing control to the native lifecycle operation. Do not perform stale mask snapshots or restore arbitrary COUNT/MODE. Critical nesting must follow the existing masked-entry contract; no recursive BIOS syscall from IRQ. Exact pending/BIOS effects are installation prerequisites, not guessed here.

Once terminated, never rearm until complete emulated-machine shutdown. A generation word is not a hardware interrupt identity. This stage needs no seamless in-session restore and no new user-facing audio-quality choice.

## Finite acceptance

Same baseline and candidate path: title -> first automatic battle demo -> return to title. Positive counter with continued native dispatcher exit and original audio/video transitions; no exception/hang, no unhandled owner change, no count after stop, no IRQ storm/fallback ack. No SPU/music-clock changes at this stage. Then shutdown and cold boot accepted baseline. No additional user audition is requested for heartbeat-only verification.

If a guard terminates before the full route, record that bounded result; do not label the route passed. An unexpected writer is a concrete failed assumption to resolve, not authorization to suppress the guard. Success authorizes a design decision for an owned-commit trial, not general gameplay or all-song release.

## Outstanding before build

- Selected BIOS implementation for C0/0A and critical syscall result/state.
- Final timer mode/target and pending-stop ordering validated against that contract.
- Real nonoverlapping resident allocation and hook preimages, linked setup/disarm tests.

The heartbeat's synthetic addresses are not such allocation. Current artifacts remain code-only, unlinked, uninstalled.

## Selected-BIOS gate closed statically (23:09 UTC)

Existing user-provided scph7000.bin SHA256 `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28` was inspected locally, not newly fetched/exported. C0/0A maps to RAM15D8 (ROM110D8): swaps flag at8600+counter*4, returns prior value, no hardware writes. Timer2 flag8608 defaults1. Timer2 consumer1990..19C4 acknowledges I_STAT bit6 and returns from exception only when that flag is nonzero; zero permits normal native dispatch. Native register/unregister's0/1 choices therefore match the manual native dispatcher / BIOS automatic paths.

SYS1 at1A60..1A94 checks saved exception SR&404, returns1 only if both set, and clears404. SYS2 at1A98..1AA8 sets404. Exception returnF40..1014 restores HI/LO, SR, GPR and RFE; live SR401 in the accepted pre-syscall wrapper corresponds to the saved previous-enable position404 after exception entry. Reusing that wrapper and result1-only leave is consistent with this BIOS. These are selected-binary static facts, not a runtime timing pass.

Accordingly the first outstanding item above is closed. Pending-bit handling is **not** supplied by C0/0A itself; use the established dispatcher/I_STAT semantics in the explicit stop sequence. Remaining: final timer constant/period check and real linked allocation/setup/disarm verification before the bounded runtime route.

## Candidate timer constants checked against official implementation

Counter2 /8, target8448 (0x2100), MODE0x258 (target-reset, target-IRQ, repeat, /8, pulse, sync disabled) yields33868800/(8*8448)=44100/88Hz in the inspected DuckStation source revisiondd4a0eb77, whose /8 path uses modulo-target with no extra reset delay. Source blob15206dbdac591f0c4113cfab423d25cd56c2194f. See IRQ_REGISTRAR_STATIC.md for URLs. The inspected source revision has not here been matched to the installed binary0.1-12442: runtime cadence remains a check, not a verified local frequency. Real-hardware reset timing differs in published documentation; this trial target is unmodified DuckStation, not hardware certification.

With constants established as an implementation-backed candidate, the next actual work is linked one-shot arm/stop, allocated code/state and hook preimage validation. Do not add an open-ended all-overlay proof gate to this isolated trial. Native conflicts detected in the bounded route still terminate the experiment.
