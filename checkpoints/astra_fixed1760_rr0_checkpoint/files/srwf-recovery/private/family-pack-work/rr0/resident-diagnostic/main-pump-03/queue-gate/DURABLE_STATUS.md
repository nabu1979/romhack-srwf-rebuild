# Deferred native bank Close: regular MAIN pump + queue backpressure

2026-10-30 UTC. FINAL09a9 linkedcandidate; ONE separatelyauthorizedmedia04verified; noGUI/repo/upload. Preserve
all prior source/build/report/media01/02/03. Parent owns next actual GUI decision.

## Concrete actual failure / causal reproduction

After media03's successful ONE Stop fade, one same-No16 Play stalled~18s. Old
RRD session/gen1, seq_closed1/vab_deferred1/vab_closed0/stop_requested1/fault0;
RRA dirty0/errors0/failed0/unknown0/pinned1; clock active1/reason0; RBG pending0/
fault0/producerfault0. IRQservice continued (service_calls0xDDE). Nativebusy was
NOT read before rollback; no reopening/retry was used to obtain it.

On exact71e6 linked code the model reproduced this state with nativebusy1:
Stop/Close/VabClose once,5ordinarytails -> dirty0/ready, then EIGHT original
MAIN54308 frames do not free/unpin. Existing API-only MAIN pumps were gone by the
time IRQ observations proved quiet. IRQ correctly must NOT free allocator state.
`../tests/old71/main-pump.json` is the causal report, not a GUI RAM export.

## Supported MAIN context and exact native behavior

Authenticated original F SHA8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d.
Game init constructs54308 at54094/54098 and registers it at8014783C (540A0).
Shutdown compares that same pointer at54224/54230 and clears it at5423C.
Normal game frame loop6739C..673C0 iterates16callbacks from80147838 and calls
through JALR673AC. It ignores callback return:673B4 increments slot index and
673B8 overwrites v0 with the loop comparison. This is MAIN, not SPU IRQ.
Original54308..543DC reads no incoming stack arguments; its stack loads16/20
restore its own savedS0/RA. Native Close/free does not call this game callback.

The initial8a74 pump-only candidate passes3cleanup, idle/activeABI,18fallback and
39native regressions, and is preserved under the parent directory. However the
original OpenHead−1 branch546A8→548F0 pops a queued load at5491C/54924. Returning
−1 from the existing Head guard alone is not an automatic retry. A pump must
therefore preserve queued commands while the prior requested Close is retained.

## Current09a9 implementation

Only NEW `src/rr0_main_pump.c/.S` change from the pump baseline; all oldRRA/RBG/
strict/write/free code is unchanged. Native game callback entry54308/0C gets two
scalar patches. Wrapper replays displaced addiuSP−24/LUIv08014 once and continues
54310. Registered pointer remains54308, so native shutdown comparison still works.

Before/after the original callback, service EXISTING lpr_rr0_main_service with
ONE outer native exclusion covering guard/free, finish_bank and SR descriptor
release. Existing nativebusy1/identity/physicalquiet checks stay mandatory.

After pre-service, if generic bank Close is pending or a held RRD sequence was
closed, return bounded no-progress0 WITHOUT dispatching/popping another BGM
command. Queue/control state stays intact; other MAIN slots and ordinary IRQ/
tails continue. Once quiet/free reconciles, the SAME queued command dispatches
normally once. No fake allocation/success, active spin, extra Flush, score tick,
timer/IRQ, global reset, or foreign write. New own diagnostic counters are
frames/pending_calls/ready_calls/busy_skips/closed/unpinned/blocked (28bytes).

Unblocked native v0/v1, GP/SP/RA, callee-saved registers and HI/LO are preserved,
including native type5 MUL results; public SP0/4 aligns resident C to8. Blocked
path returns0 (ignored by native scheduler), preserves incoming v1/HI/LO and
never enters the original dispatcher. This is explicit resource backpressure,
not a claim of native equivalence while intentionally blocked.

## Current qualification

Compact233472bytes SHA09a9fa1f75e140ba187ec7dd025fb78f2682120caf32ba8befb899e9e1dda039.
Hook metadata35native+loaderSetMem8=36 (<40),160index words; source/preimages PASS.
Independent Terra source/idle+active original-control equivalence PASS at public
SP0/4; nativeRAM same excludingstack+28owncounterbytes. Existing8a74 independent
MAINfreeonce/busy0/stationary tests PASS; final09a9 samecompiled pending-queue4cases,18fallback, dynamicENVX/UIfade and ALL39 native
regressions PASS. Busy0/physical-not-ready/stationaryCOUNT preservequeue count/
readptr/word/fullnativecontrolhash and nativebody0; afterordinaryquiet/free the
SAMEqueued command dispatches once/pops naturally with no retry/reissue.
No-held idle/activeABI passes atbothSPalignments, preservingnativeMUL HI/LO.
Reports under `tests/`; source/hashcheck terminal, no candidate edits afterward.

Full65 link4067328bytes/124KiBheadroom;43 codeobjects matchcompact/full andall44
media03 pre-linkobjects (musical/adapter/guard/data) remain byte-identical. Only
these two MAINwrapper/service objects are added. `object-delta.json` pinsidentity.

Actual next coldboot/No16 same-cue replay/nativeNo17 transition is NOT run on09a9.
Media03 remains unchanged and its retained0x20 fade flag is expected; corrected
protocol/erratum are preserved separately. After terminal tests root separately
authorized ONE media04; exact19loadercases/36hooks+160index/preimages/sectorlayout
PASS,5960ownedchangedsectorsandfullrawreadbackPASS. SameBGM/bankbytes/old33hook
locations/preimages/targets, only2gameMAINentrywords added. BIN SHA
a497ac167609702f5d354978a33beaeb863c834104b57e1d3d5e0d2a52f9fba4.
`../../media-04/NORMAL_BOOT_PROTOCOL.md` +newcountermap handedroot/GUIowner:
ONEStopfade (20retainedexpected) -> ONESameNo16Play (automaticMAINclosed/unpin,
newsession/gen) -> ONENextNo17nativePlay. ActualendtoendGUIgate remainsroot-owned;
thispreparationworkerhasnotclaimedruntimeacceptanceorperformedGUI.
