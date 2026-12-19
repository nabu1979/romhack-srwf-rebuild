# RR0 isolated resident diagnostic — final linked candidate

2026-10-30 UTC. **PASS_LOCAL_INTEGRATION; ONE PRIVATE VERIFIED IMAGE; NOT BOOTED/ADOPTED.**
No GUI, installation, repository write, ROM/BIOS upload/export, savestate or
production adoption. Root subsequently authorized ONE private image emission;
see `media-01/emission.json` and `NORMAL_BOOT_PROTOCOL.md`. Prior `flush-consumption/`
25-file source-only manifest remains byte-exact. This active work is excluded
from the separate frozen105-operation source-publication candidate.

## Exact candidate

| | Compact record9 diagnostic | Full65 same-code link |
|---|---|---|
| Directory | `build-compact9-final/` | `build-full-final/` |
| Resident bytes | 229376 | 4063232 |
| SHA256 | `d95582aac360f8b537f6f4ec6bbfcd7a1e18ff4c1f31a3e65248521748820c74` | `cc2f6a3d0686b9895692803f32583ef26567dc8e499e55ec7c6a9070f880de23` |

All41 pre-link code objects are byte-identical between these builds. Only data,
streams and included profiles differ. Both link with no undefined symbols and
pass changed-object MIPS-I opcode checks. Full65 stays128KiB below the saved
4MiB expansion contract; it retains the canonical14 VAB refusals. Its unchanged
850M-instruction/32-minute full catalogue cold scan was not repeated. Compact9
executes the same changed glue and actual init/selected validation in the focused
instruction matrix; no claim of full65 execution equivalence is substituted.

`build.json` pins every input source and hook preimage; `same-code-objects-final.json`
pins object identity. Explicit build/run contract is pinned original F + local
SCPH7000 BIOS + DuckStation `dd4a0eb77`, CPU100%, standard8MiB, controlled normal
title/menu/BGM audition, no cheats/debugger/raw register changes, no state or
configuration transitions. Run ID is `0x26103001` for one future cold trial;
compile-time attestation does not discover actual host settings.

## Original-duration converter capability

`converter/` mints `owned-natural-completion-v1`, not a relabel of the old
conditional bundle. Original source durations are restored for137 RR0 notes in
each first/steady stream. Onset/control/pitch/group/silent-event schedules stay
unchanged; source clock first+2steady replay covers8537 onsets,8536 gate-offs and
119971 updates. Profile, ADPCM, VH and source-LFO metadata remain byte-identical
to authenticated canonical record9 assets. Two immutable certificates cover
region0/sample0/key36/pitch2048 and region9/sample8/key60/pitch1024, exact target
ADSR1/2 `0x0CFF/0x5FC0`, known nonrepeating ADPCM terminal data and no unsupported
noise/pitch modulation. Generated game-derived files remain private/excluded
from source-only checkpoints.

Finite ideal-ENDX scenarios peak3 retained RR0 voices and15–19 all-note leases
(excluding ordinary non-RR tails). The no-ENDX scenario retains411: this is NOT
a universal24-voice or allocator-contention proof. Actual native allocator/drop
policy is preserved; strict exhaustion fails closed rather than inventing time
or stealing a voice independently.

## Concrete native wiring

Changed files are NEW copies in `src/`; frozen originals remain unchanged.

- `layer_strict.c` preserves dropped-note/exhaustion classification, then tracks
  actual successful note commits. Musical RR0 off is separate from explicit
  cancel/pause/Stop/Close. Full native valid/live/calculated identity stays held
  until actual owned release; non-RR notes retain their musical native-stop path.
- Exact ordinary Flush wrapper at `0x800FA9BC`; final KOFF/KON helper taps at
  `0x800FE088/0x800FE0A8`. Original Flush/helper executes once; no extra Flush,
  score tick, timer write, MODE read, timer lease or new IRQ. Existing native
  exclusion covers exact emit through ENDX synchronization/pending-mask polling.
- Global cold-history producer additionally drains old pending hardware KON
  BEFORE forwarding KOFF, preventing KOFF-then-old-KON restart. Both taps are
  required; same-Flush ON/OFF never counts as OFF-after-ON. Both bounded producer
  loops share their own4096 iteration budgets; no clock-progress spin exists.
- Native KeyOn common epilogue tap at `0x800FEF70/74` replays displaced return
  instructions. Existing allocator observer captures assignment epochs before
  metadata; the epilogue checks actual post-assignment VAB even after native
  Stop. Only this held-bank calculated call, marked *inside* exclusion around
  native KeyOn, is exempt from foreign history. All other assignments are
  tracked from cold hook activation, not merely after first RR0 bind.
- Callback tail services ownership/bank proofs BEFORE bound/fault/paused/stopped
  early-outs. Idle/failed score dispatch cannot abandon retained bank cleanup.
- Native sequence Close may reset software before samples become quiet. All7
  direct `SsVabClose` callers are guarded. Sample allocation loadedflag remains1
  until positive quiescence; original occupied `VabOpenHead` cannot reuse it.
- Actual allocator free is MAIN-only, never IRQ tail (which could interrupt main
  allocator work). MAIN checks native busy1, loadedflag/address/header identity,
  current run stamp and proof. Two original `VabOpenHead` calls pump cleanup
  BEFORE allocating. Pending opens return ordinary failure `-1`; pending Play
  returns without replacing session/epochs. No ghost/fake allocation is returned.
- Stop-only replay clears only exact native context flag4 after authenticated
  same owner/session/VAB/address/header/native-generation quiet reconciliation.
  Unknown flags remain refused by unchanged `snv_init`. Historical faults are
  not erased merely to reopen score dispatch.

The14 new scalar rows combine with19 existing BGM/tail/allocator rows to33;
loader-owned SetMem8 later makes34, below the existing40-hook bound. No loader
or media was emitted here. Parent must compose/read back the exact hook plan
before any actual trial; no partial hook publication is qualified.

## Two distinct bank-retirement paths

### Owned RR0/current source bank

Exact onset consumption -> fresh CPU-max >=8 samples -> own ENDX after original
musical gate -> actual `sln_off`/owned Stop and acknowledgement. Explicit force
bypasses musical completion, never ownership. Its captured post-Stop token then
requires exact later KOFF consumption, >=8 conservative samples, synchronized
ENVX0 and IRQ9 disabled before bank-safe completion.

Actual ordinary Flush clears native record halfword+6 and allocator age can
change +2. The private read-only `released_same_bank` certificate tolerates ONLY
those reviewed bookkeeping fields (volume only unchanged or zero), while every
other54-byte record field, full epoch, inactive native/shadow lease, identity and
pending-trigger guard remains. It does NOT weaken `srt_apply` write authority.
Native failures retain known recovery state; an unexpected foreign same-VAB
assignment during a held RR0 bank remains a conservative unknown hold, not an
automatic permission to free someone else's lifetime.

### Prior ordinary/native bank generations

`generation-guard/` fixes permanent false-blocking of reused bank IDs without
an arbitrary reset. It retains each bank's historical physical reader mask even
when a voice is reassigned. For every reader it requires a consumed OFF serial
strictly later than its latest ON, matching current physical epoch, stopped
native record/zero automatic callbacks and no native/hardware pending trigger.
Baseline a fresh qualified clock AFTER these guards; after >=8 samples repeat
guards and synchronized ENVX0. Pinned `TickADSR` checks Release's zero target even
when the release counter never ticks. Thus this proves Off after the delay,
without inventing a finite release duration or assuming native Stop zeros pitch.

Only a requested actual MAIN native VAB Close, unchanged allocation identity,
loaded1→0 and fresh native loaded-count decrement complete that generation and
clear ONLY its history/poison. Failed/uncertain native close is attempted at most
once and stays retained. The old RRD snapshot stores native generation and may
not resurrect or authorize Stop-context replay after a same-ID/address/header
reuse. Independent reuse tests cover three consecutive generations and preserve
other banks' history.

A stopped/unqualified counter, nonzero ENVX/infinite tail, active historical
reader, epoch change, identity mismatch or failed native postcondition retains
allocation and returns bounded pending/failure. Neither native state0, ENDX alone,
nominal60Hz nor an incidental native void return is bank-free authority.

## Qualification and checks

- `run-domain/`:65566 host/sanitized cases,272 authenticated original F/BIOS
  counter-API cases, seven pinned official source hashes. Native/BIOS SetRCnt
  clears MODE before TARGET, avoiding the read-visible target-hold alias. The
  controlled title/menu writer completeness remains an explicit diagnostic
  contract assumption, not an exhaustive overlay/cheat/host-mutation proof.
- Resident adapter fork:1081 host cases (including reviewed bookkeeping changes,
  generic non-RR0 force ordering and same-bank physical supersession), ASan/UBSan.
- Generation module:46 host assertion groups, ASan/UBSan and pinned MIPS-I scan;
  independently rerun plus a three-generation same-ID/address/header test.
- Original native instruction subsets:60 same-VAB SeqClose record-preservation,
  54 VabClose/free behavior,34 occupied-head rejection,30 native Stop pitch tests.
  Original Stop demonstrably does NOT zero shadow/hardware pitch: the bank proof
  does not depend on that false liveness premise.
- Independent KeyOn epilogue/native-wrapper ABI probes cover masks/errors,
  SPmod8=0/4, original outputs/callee registers/HI/LO and adversarial C homes.
- Final independent changed-glue/generation review found no additional blocking
  safety defect after the saved-generation fix. Actual linked regression is
  separate; the review does not claim it ran those cases or approve runtime.

Actual final compact instruction matrix: **39 cases PASS**, public SPmod8=0/4.
Cold init19601670 instructions and first Play34985505 instructions execute;8
ordinary ticks give66 source updates and4 native KeyOns. Actual generic Close ->
exact KOFF/8/ENVX0 -> MAIN free/coalescing -> same-ID/address/header OpenHead ->
Body/TransCompleted -> generation reset -> full RRD Play/onsets passes. Stop-only
same-VAB replay also passes. The matrix uses actual linked C/ASM and authenticated
native instructions, with synthetic8MiB RAM/MMIO and declared BIOS/DMA completion
oracles, not actual DMA bytes, decoder, emulator/IRQ/WCET/audio acceptance.

## ONE authorized private emission and remaining bounded gates

1. Local instruction and private packaging gates PASSED. ONE image only was
   emitted after19 exact loader fault cases and independent sector reconstruction;
   all raw bytes read back. No original input or other PS payload was changed.
   Mapping correction: No16->logical/archive7->SS9 (old family archive16 was No20).
   ImageSHA8180cce7e85e1ded577e0b0bf3bbaa460434d1a3c95fe305d3a11344756be71b;
   all5958 changed sectors read back, others unchanged.19 loader fault cases pass.
   Wrapper uses19 sectors plus112 core sectors in authenticated blank214264..214413,
   preserving18 blank sectors, final gap and CDDA. Exact protocol/counter addresses
   are under `media-01/`. This is not yet actual boot/audio acceptance.
2. Root/GUI owner must verify actual F/BIOS/core/CPU100/8MiB and exact image hash,
   then execute the finite protocol. No old savestate/reload.
3. One bounded actual NORMAL cold title/menu -> SoundTestNo16 record9 route. Check
   real bank-generation progress and original caller retry behavior: pending
   Open legitimately returns-1 until ordinary Flush/quiet and later MAIN service.
   Explicit test retries are not proof the game's UI automatically retries.
4. Verify actual original-duration RR0 onset/end/Stop/replay counters, allocator
   capacity/SE contention, retained-bank cleanup, audio and unchanged baseline
   recovery. No production/all65/full-song quality claim precedes this trial.

Reproduce the current local link with `build_resident.py --out NEW --run-id
0x26103001 --diagnostic-launch-contract --compact9`; omit compact9 for same-code
full65. Converter regeneration and source-clock tests are documented under
`converter/`; they require authenticated existing local inputs/cache. Use only
source/hash/counter artifacts from the final source-only inventory; exclude all
generated scores/plans/profile/VH/ADPCM, objects/ELFs/core binaries, caches and
failed/intermediate build logs from publication. This inventory is not approval
to save/push or activate the diagnostic.
