# F one-shot heartbeat: isolated linked runtime candidate

2026-10-28 UTC. Separate follow-on to the frozen15-file analysis/model checkpoint. `PREVIOUS_CHECKPOINT.json` records that checkpoint; do not silently replace it with these implementation files.

## Candidate

Build source: `link_codegen.py`, `build_candidate.py`. `repack_heartbeat.py` builds a separate local disc; runtime observations are in `RUNTIME_OBSERVATIONS.md`. Candidate media and captures remain local, excluded from source-only checkpoint. Parent authorized the isolated heartbeat route; no music scheduling change is connected.

Authenticated original SHA2568b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d and clean v007 resident SHA2560c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1 are required. Prefix45056 bytes and all21 accepted patches remain unchanged. The separate8192-byte extension begins8020B000, actual code ends8020C294 (4756 bytes), state begins8020C800, allocation ends8020D000. Total payload53248 bytes.36 patches; generated loader code/data2284 bytes fits4096.

The start hook replaces only JAL at80053FE4, preserves its delay NOP, calls original SsStart2 once, saves returned GPR/HI/LO, attempts arm, restores returned state and returns80053FEC. No unsafe relocation of the JAL-containing pair at80053FEC. Seven terminal hooks preserve incoming state, perform bounded stop when relevant, replay native pair exactly once, then resume the correct original branch/continuation. Generic registrar and counter hooks recognize own/internal operations to avoid recursive teardown.

Arm obtains accepted critical wrapper result1, checks identity pointers/native initialization/VBlank/callback/masks/pending, and never retries in this machine. Native registration and slot/mask readback precede any timer write, so registration failure does not leave changed timer target/count. Successful registration configures timer2 MODE200 (IRQ off), TARGET2100, COUNT0, clears pending bit6 only, marks enable/generation, then MODE258. MODE is never read. Termination clears enable/generation, disables timer IRQ generation only if configured, acknowledges bit6 and unregisters its still-owned callback. No in-session rearm, arbitrary-state restore, global Flush or SPU operation.

State words atC800: +0 enable, +4 generation, +8 expected generation, +12 inflight, +16 ticks(saturating), +20 attempted/terminal(0/1/2), +24 internal-call, +28 timer-configured. These diagnostics are not a persistent gameplay API.

## Executed verification

- `python test_link.py`:100 cases PASS, original hook replay including branch outcomes, native-first exactly-once call, returned GPR/HI/LO preservation, mainline reject guards and registration failure, own-call/foreign selector bypass, terminal stop,4/8-aligned stack starts, load-delay hazard absence. Maximum272 modeled custom instructions; native/BIOS calls stubbed, therefore **not total cycle/stack certification**.
- `python review_test.py`:8 ABI-clobber/late-callback cases and1024 foreign pending/mask combinations PASS; nonstandard timer target1234/count99 unchanged on registration failure. I_STAT write-zero-clear semantics modeled.
- Existing loader `run_cases(candidate_dir=...)`:13 focused fault cases PASS against final candidate SHA below. Normal success publishes36 patches; all fault cases publish0. Readable authenticated-original fallback retains original code; corrupt header/body/preimage cases deliberately stop, not launch unverified code. BIOS/CRC modeled/stubbed. These guarantees concern code publication, not recovery of accepted profile's replaced original BGM data.
- Isolated runtime observations are separate in `RUNTIME_OBSERVATIONS.md`; no audible improvement or full gameplay certification claim.

Final resident SHA256 `a4b14c88ac7efe8b24e66afbe753e2a0cf1669c7e371d8e4484c5f4d47f8e7d6`.
Loader SHA256 `11958d6cbeb7eaa479964c7ca971bd52ee31d5f4ddd5e2bf6f639ed6e4cf23d5`.

## Remaining risk / exact runtime boundary (report before execution)

This is now a linked local candidate, not production acceptance. Unknown direct overlay writers remain outside identified hooks. Selected-BIOS static contracts are verified, but bounded cadence/IRQ/native callback observations are now reported separately; broader routes remain unverified. Native registrar temporarily masks all IRQs inside the excluded interval, then preserves final foreign bits. Hardware failures or unexpected callback ownership after arming cannot be called arbitrary original-state restoration; stop this isolated trial and cold boot baseline. Native transitions that trip terminal guards before completing the route are reported as bounded/inconclusive, not bypassed.

Run only the disposable cold boot -> title -> first automatic battle demo -> title path, then fully shut down and cold boot accepted baseline. Check positive bounded heartbeat, native dispatcher returns, foreign audio/video transitions, no unexpected lifecycle/owner mutation, and no late count after stop. Compare two permitted paused RAM observations of heartbeat and native VBlank counter8012EBA4 for cadence, if the native-counter increment contract is retained; no MODE read or rejected RAM export. Timing/source implementation revision still needs this runtime check. Original media and accepted v007 are not overwritten.

A passing heartbeat permits consideration of an owned-commit trial only. It does not connect the501Hz music clock, approve all F gameplay or change musical requirements. The parent authorized only this isolated candidate route. Any music-clock integration remains a separate next step.
