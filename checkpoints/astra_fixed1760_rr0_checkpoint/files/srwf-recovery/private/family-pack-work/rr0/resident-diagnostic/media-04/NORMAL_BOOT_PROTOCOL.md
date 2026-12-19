# Media04 — ONE normal fade / same-cue replay / native-cue lifecycle trial

**Root assigns GUI ownership. Preparation worker did not use GUI.**
Failed media01–03 remain intact. No repo/upload/production adoption or savestate.

CUE: `/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-04/SRWF_RR0_record9_SoundTestNo16_MAINgate_private.cue`

BIN SHA256 `a497ac167609702f5d354978a33beaeb863c834104b57e1d3d5e0d2a52f9fba4`.
CUE SHA256 `4093f9d16043cdaf0181523eabfe550d9111cafb821a6e4c0c306c4320f1d052`.
Core `09a9fa1f75e140ba187ec7dd025fb78f2682120caf32ba8befb899e9e1dda039`;
index-bound core `d9f18d011e32a1d8e5aaf211d0639ae1314141decb702cd8392b76ef11d1bbb9`.

Only No16→logical/archive7→SSrecord9 is replaced; VB110704/VH12832bytes.
No17→logical/archive17 is original native PS content. All79 other payloads and
original disk EXE/CDDA/finalgap are exact. This is technical, not title mapping.

## Correct semantics (do not repeat prior protocol errors)

ONE SoundTest Stop is fade-to-zero, NOT native Stop/Close/free. **Native flag0x20
is retained normally** (completion clears0x10, not20). Source updates/bound/pins
may remain while silently playing. Do not repeat Stop or clear flags to force
unbind. Actual Close/reload is exercised by the subsequent ONE Play requests.

Media04 adds regular MAIN allocator progress and bounded queue backpressure:
if old requested Close is retained, keep the existing command untouched. Other
MAIN slots/ordinary IRQ continue; once quiet/free completes, dispatch that SAME
command normally once. Never manually retry/reissue Play to manufacture success.

## Finite normal procedure

Guest-running observation time is bounded per phase; pause only for small own
snapshots. Use ordinary verified UI mapping, not debug writes/special routes.

1. **Cold boot:** exact image; pinned DuckStation dd4a0eb77/0.1-12442, CPU100%,
   standard8MiB, SCPH7000 BIOS SHA
   `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`.
   No resume/state/config transitions/cheats. Record any natural attract-demo
   history rather than assuming IDs unused. Normal title/options -> No16 ->
   Play ONCE. Within10s of visible Play return require record9/bound1/custom1,
   source_steps>100 and rising, all fault/error/failed/unknown/drop0.
2. **RR0:** ordinary playback <=60s from confirmed record9 start. Require
   consumed>0 AND natural releases>0/errors0, passing first scoretick3935
   (last_tick may reset on loops). MAIN frames must advance. Capture baseline
   session/generation and MAIN closed/unpinned counts before the next step.
3. **ONE Stop:** highlight square Stop, activate ONCE. Run <=10s. Native BGM
   state0x83→0x81 and OWN context volumes(+0x5C/+0x5E) become0; **flags0x20 may
   remain**. Require errors/failed/unknown/fault0. Source/bound/pins may continue
   by design. Do NOT repeat Stop based on continuing counters or retained20.
4. **ONE same-No16 Play:** highlight Play triangle, activate ONCE. Run <=20s for
   queued close/load/Play, with no manual retry. Require NEW session+selected
   generation, record9/bound1/custom1, then >=100 further source updates after
   observing the new bind. MAIN closed AND unpinned counters must increase from
   the old-bind baseline: this proves old requested owned-bank retirement and
   descriptor release, even if bank ID/address are reused. Brief blocked/pending
   counts are expected; MAIN frames keep advancing. Errors/faults stay0.
5. **ONE Next+Play:** move Next ONCE to displayed No17 and activate Play ONCE.
   Run <=30s. Require original native audio/progress, custom_active0/lpr.bound0,
   old selected/RRA pins0, no errors/unknown/pending bank hold. MAIN closed/
   unpinned progress records old No16 retirement. Historical lpr.record may still
   be9; it is NOT the native cue number. Once native dispatch is active, custom
   source_steps stop while native tail ticks continue.
6. Close without Save State for Resume; release GUI ownership. Root may coldboot
   unchanged baseline. No extra in-game Stop is necessary.

Any phase timeout/fault/drop/misroute/bad audio/stuck load terminates this single
trial. Before rollback, capture only these own counters and optional pending
fields below if available. Do not reopen/retry merely to fill missing evidence.

## NEW09a9 own counter addresses — never reuse media03 addresses

Exact compiled MIPS offsetof map: `counter-addresses.json`. Read individual values
or these small OWN diagnostic rows only; no RAM/state export or memory changes.

| Own field | Address | Width |
|---|---|---:|
| Record | `0x80231EF4` | u32 |
| Source updates | `0x80231EE4` | u32 |
| Bound | `0x80231EFD` | u8 |
| Runtime fault | `0x80231EFF` | u8 |
| Custom active | `0x80235068` | u32 |
| Trial fault | `0x80235064` | u32 |
| Selected generation | `0x80235318` | u32 |
| Custom native session | `0x8023531C` | u32 |
| Current own VAB ID | `0x80235320` | u32 |
| Old sequence closed | `0x80235330` | u32 |
| VAB Close deferred | `0x80235334` | u32 |
| VAB Close acknowledged | `0x80235338` | u32 |
| RRD fault | `0x8023533C` | u32 |
| Certified KON consumed | `0x802363FC` | u32 |
| Natural releases | `0x80236400` | u32 |
| RR0 errors | `0x80236408` | u32 |
| Dirty physical reader mask | `0x802363E0` | u32 |
| RRA pin | `0x8023640C` | u8 |
| RRA failed | `0x80236411` | u8 |
| Unknown lifetime | `0x80236413` | u8 |
| Selected pin | `0x802322D4` | u8 |
| Own native context pointer | `0x80235090` | u32 |
| Generic pending banks | `0x802364F0` | u32 |
| Generic faults | `0x80236508` | u32 |
| Producer fault | `0x8023658D` | u8 |
| Clock active | `0x80236420` | u8 |
| Clock invalidation reason | `0x8023641C` | u32 |

MAIN diagnostic row (seven OWN u32 values):

| Field | Address |
|---|---|
| frames | `0x80238BA0` |
| pending_calls | `0x80238BA4` |
| ready_calls | `0x80238BA8` |
| busy_skips | `0x80238BAC` |
| closed | `0x80238BB0` |
| unpinned | `0x80238BB4` |
| blocked | `0x80238BB8` |

Counters saturate; pending/ready/busy count service calls, blocked counts frames.
closed/unpinned are cumulative owned-RRD transitions, not generic-bank counters.
Native body is intentionally not dispatched while blocked; other callbacks run.

If still pending at a deadline, record MAIN row + RRD seq_closed/deferred/closed,
RRA dirty/failed/unknown and generic pending/faults. Optional SMALL native scalars:
- Nativebusy u32 `0x8012D010` (free requires1).
- BGM queue count u8 `0x80145969`, load stage u8 `0x8014596A`, state u8 `0x8014596B`.
- Queue read pointer u32 `0x80145834`; last dispatched command u32 `0x8014582C`.
- Registered callback u32 `0x8014783C`, expected0x80054308 (entry is wrapped).
Do not dump/follow the whole queue. If frames advance + ready/busy counters rise,
the snapshot distinguishes retained physical proof, allocator-busy, and request
progress without calling a helper or writing native state.

While custom_active1, fade volumes are individual halfwords at verified OWN
native.seq_context +0x5C/+0x5E; flags u32+0x98. Do not follow that old custom
pointer after original No17 takes over. Configured control master != live fade.

## Verified packaging/model gates

Core233472bytes atLBA214283..214397; wrapper38912bytes at214264..214283,
code/data3120bytes.16blank sectors/finalgap/CDDA remain unchanged.5960owned
changed sectors fully read back, outside map original. Old33native hook sites/
preimages/targets identical plus2 GAME MAIN entry words; loaderSetMem8 makes36,
with160index words. Exact loader19cases pass36+160 success/0+0 failure, no copy
acceleration/load hazards. Same-candidate queue4 +idle/activeABI +18fallback +39
native lifecycle regressions pass;43codeobjects match compact/full, all44media03
objects unchanged. Actual normal GUI replay/native-cue/audio qualification is THIS
trial's purpose, not inferred from the model. No full65/WCET/adoption claim.
