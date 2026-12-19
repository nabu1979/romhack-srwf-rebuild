# Quiet fallback: actual separately linked instruction tests

Tested core: `71e6e2a210fbc4c85236896b5c55f0c9f97e6488ffc6c676fa29e138fa13e864`
(233472 bytes). These tests write only this directory. No frozen prior source,
build, test report, media, repository, emulator state or GUI is modified.

## Terminal results

- `focused.json`: **18 cases pass**, consumed and unconsumed old release hazards.
  Actual native SE frontend0x800FF10C internally calls owner33, and the allocator
  naturally selects an old held physical voice. Metadata reassignment, replacement
  KON consumption, and positive ENVX retain the old bank without score errors.
  Actual native SEoff0x800FF1F8 plus ordinary Flush, fresh qualified>=8 samples,
  and supplied synchronized ENVX0 clears the old hazard. Source progression then
  resumes; separate explicit Stop/Close/deferred VabClose/MAIN-free controls pass.
  Stationary COUNT, native pending OFF without Flush, same-Flush OFF+ON, and a
  later new ON serial all retain the hold.
- `dynamic-envx.json`: changing-positive release ENVX passes40 native ticks /
  334 source steps, retaining positive releases until explicit zero and quiet.
- `ui-linked-completion.json`: actual original0501007F queue/MAIN command and
  ordinary tick/Flush finish their fade at master/context volume0, state0x81,
  source steps1144, runtimebound1, all faults0. **Original policy does not call
  Stop, SeqClose or VabClose on this fade completion** (all call counts0); bank
  loaded1 and stop_requested0 are expected. This is not relabeled as explicit
  Stop/Close/free acceptance.
- `ui-original-components.json`: independent original queue/MAIN/native-ramp
  component execution likewise finishes at callback128/state81/volume0 with no
  implicit Stop/Close/free, unchanged through callback132.
- `regressions.json`: **all39 previous changed-glue linked/native cases pass**
  on this new core, both public stack alignments. Includes actual Stop-only second
  Play and actual free/coalesce->same-ID/address/header OpenHead->BodyPartly /
  TransCompleted->generation2->fresh RRD bind/onsets. The original game's entire
  archive-load/UI replay caller is not claimed to be modeled.

## Fidelity and negative-input notes

`boot.py` compiles C offsets under the pinned MIPS ABI, executes real init/Play,
then `quiet_cases.py` runs all cases. Original native instructions, changed linked
code, original allocator choices, ordinary Flush and global ON/OFF producer are
executed. Synthetic native VAB/context tables, BIOS/DMA endpoints, timer ticks and
explicit release ENVX remain model assumptions. This is not actual GUI, audio,
full-song, complete ADPCM/ADSR, DuckStation timing, WCET or production acceptance.
The native sequence SE manager/owner1 is not executed here; direct owner33 is a
legal native SE frontend test, not a claim of GUI SE identity.

For the contradictory ON/OFF negative cases, the original Flush filters a direct
pre-Flush RAMKON contradiction. The final tests therefore inject a one-shot
**explicit adversarial a1 mask at the original KON-helper JAL**; unchanged helper
and producer then execute. No runtime code is patched, and this is not asserted
as a normally reachable software input. It isolates the global serial guard.

Private objects/caches/binaries and all game-derived inputs are excluded from the
source-only inventory. No RAM snapshot is written or loaded. One initial import
race while authoring the test module was recovered in the same initialized
in-memory VM; it was not a guest/runtime fault or a substituted build.
