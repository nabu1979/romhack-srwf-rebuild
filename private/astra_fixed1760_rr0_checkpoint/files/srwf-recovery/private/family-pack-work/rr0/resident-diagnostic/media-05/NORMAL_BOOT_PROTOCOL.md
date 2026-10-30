# Media05 — diagnostic-only ONE normal fade / replay / native-cue trial

**Root assigns GUI ownership. Preparation worker did not use GUI.**
Media01–04 remain intact; no new behavior fix is claimed. No repo/upload/production adoption or savestate.

CUE: `/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-05/SRWF_RR0_record9_SoundTestNo16_MAINprobe_private.cue`

BIN SHA256 `62ff6a8b234ef731f56074c9e70be94e717e802706e3066405912a3829dd2ec0`.
CUE SHA256 `22a44275432f9e6b772e5fa0289435676102fba383c31a75728856643da81d1c`.
Core `f3d8a28828ea4be7cc60d3cb4886e8e2ffdd02cfa1ab1f7e6c3f051289a58258`;
index-bound core `62f2c2cbcfde51656dc9fabcd3a01d73af67ce3efc19260493aa855f84da7494`.

Only No16→logical/archive7→SSrecord9 is replaced; VB110704/VH12832bytes.
No17→logical/archive17 is original native PS content. All79 other payloads and
original disk EXE/CDDA/finalgap are exact. This is technical, not title mapping.

## Correct semantics (do not repeat prior protocol errors)

ONE SoundTest Stop is fade-to-zero, NOT native Stop/Close/free. **Native flag0x20
is retained normally** (completion clears0x10, not20). Source updates/bound/pins
may remain while silently playing. Do not repeat Stop or clear flags to force
unbind. Actual Close/reload is exercised by the subsequent ONE Play requests.

Media05 adds only coherent own diagnostic probes to media04. Existing MAIN
allocator progress and bounded queue backpressure remain unchanged:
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

## NEW f3d8 own addresses — never reuse media04 or draft addresses

Exact compiled MIPS offsetof map: `counter-addresses.json`. Read individual values
or these small OWN diagnostic rows only; no RAM/state export or memory changes.

| Own field | Address | Width |
|---|---|---:|
| Record | `0x802322E4` | u32 |
| Source updates | `0x802322D4` | u32 |
| Bound | `0x802322ED` | u8 |
| Runtime fault | `0x802322EF` | u8 |
| Custom active | `0x80235458` | u32 |
| Trial fault | `0x80235454` | u32 |
| Selected generation | `0x80235708` | u32 |
| Custom native session | `0x8023570C` | u32 |
| Current own VAB ID | `0x80235710` | u32 |
| Old sequence closed | `0x80235720` | u32 |
| VAB Close deferred | `0x80235724` | u32 |
| VAB Close acknowledged | `0x80235728` | u32 |
| RRD fault | `0x8023572C` | u32 |
| Certified KON consumed | `0x802367EC` | u32 |
| Natural releases | `0x802367F0` | u32 |
| RR0 errors | `0x802367F8` | u32 |
| Dirty physical reader mask | `0x802367D0` | u32 |
| RRA pin | `0x802367FC` | u8 |
| RRA failed | `0x80236801` | u8 |
| Unknown lifetime | `0x80236803` | u8 |
| Selected pin | `0x802326C4` | u8 |
| Own native context pointer | `0x80235480` | u32 |
| Generic pending banks | `0x802368E0` | u32 |
| Generic faults | `0x802368F8` | u32 |
| Producer fault | `0x8023697D` | u8 |
| Clock active | `0x80236810` | u8 |
| Clock invalidation reason | `0x8023680C` | u32 |

## Mandatory evidence at EVERY paused counter snapshot

Save the actual displayed OWN counter screenshot as a PRIVATE local PNG immediately, with the displayed address visible, then write the decoded field table before resuming. Do this at each initial/RR0/fade/replay/No17 snapshot, not only on failure. Keep unique stage-numbered filenames; never overwrite earlier evidence. Include screenshot path/hash, address, width, raw bytes/value, phase and sequence in the table. If a value is unreadable, mark UNKNOWN and retain PNG; do not guess or repair from later recollection. No raw RAM export/dump or save state. No publication/upload of PNGs.

Exact bounded aggregate region: `0x80238F90..0x8023902F` (10 rows/160 bytes; OWN MAIN counters + two probes + padding only). Read phase tag AND equal even sequence before/after. All-zero is not a capture; odd means pause interrupted publication. Use the other completed record if available, without guest execution/retry merely for missing fields. Latest records pre/post; last_blocked is ONLY a real pre-MAIN blocked decision. Compare frame/generation to distinguish historical snapshots.

| Probe field | Latest | Last actual blocked |
|---|---|---|
| sequence | `0x80238FAC` | `0x80238FEC` |
| phase | `0x80238FB0` | `0x80238FF0` |
| frame | `0x80238FB4` | `0x80238FF4` |
| generation | `0x80238FB8` | `0x80238FF8` |
| reasons | `0x80238FBC` | `0x80238FFC` |
| dirty | `0x80238FC0` | `0x80239000` |
| tracked | `0x80238FC4` | `0x80239004` |
| force | `0x80238FC8` | `0x80239008` |
| state | `0x80238FCC` | `0x8023900C` |
| bank_ready | `0x80238FD0` | `0x80239010` |
| generic_pending | `0x80238FD4` | `0x80239014` |
| native_busy | `0x80238FD8` | `0x80239018` |
| errors | `0x80238FDC` | `0x8023901C` |
| rra_state | `0x80238FE0` | `0x80239020` |
| consumed | `0x80238FE4` | `0x80239024` |
| releases | `0x80238FE8` | `0x80239028` |

Phase must be0x52010000(pre) or0x52010001(post), plus stable even sequence. Reasons bits0..4 are !pin,unknown,dirty,tracked,force. State bits0..5 are held,seq_closed,deferred,closed,stop_requested,RRDfault. RRAstate bits0..4 are pin,failed,unknown,active,stopped. Tracked/force masks cover ALL24 slots, so no 24-slot GUI walk. These fields never permit free/clear/bypass. If a held/deferred close persists, report the exact coherent masks/reasons; no speculative cause or repeated UI request.

MAIN diagnostic row (seven OWN u32 values):

| Field | Address |
|---|---|
| frames | `0x80238F90` |
| pending_calls | `0x80238F94` |
| ready_calls | `0x80238F98` |
| busy_skips | `0x80238F9C` |
| closed | `0x80238FA0` |
| unpinned | `0x80238FA4` |
| blocked | `0x80238FA8` |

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

Exact f3d8 core235520bytes occupies LBA214283..214398; wrapper38912bytes at
214264..214283. Fifteen blank sectors, final gap and CDDA remain unchanged.
Same35 native hook locations/preimages/roles; SetMem8 makes36, with160 index
words. Loader19cases and full-sector readback are reported in this media's
verification-summary.json, not inferred from the model or an earlier image.
Only MAIN C differs from09a; all musical/adapter/guard/ASM objects unchanged,
43 codeobjects identical compact/full. Finalcompactinit,49 all24 aggregate
cases,4 ABI cases,9 scalar cases pass. This is NOT a No17 causal fix or runtime
WCET/audio qualification. No full65/production adoption claim.
