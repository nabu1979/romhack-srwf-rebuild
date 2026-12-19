"""Authored finite GUI handoff from verified hashes + pinned own offsetof map."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;P=D.parent.parent;O=P/'media-04'
e=json.loads((O/'preparation.json').read_text());m=json.loads((O/'counter-addresses.json').read_text());f={x['name']:x for x in m['fields']}
cue=Path(P.parents[1]/'media-recovered/disc.cue')
# ROOT/private path is independent of the private source inventory.
private=P.parents[2];cue=private/'media-recovered/disc.cue'
newcue=cue.read_bytes().decode('ascii').replace('disc.bin',e['image_name']).encode('ascii');csha=hashlib.sha256(newcue).hexdigest()
head=f'''# Media04 — ONE normal fade / same-cue replay / native-cue lifecycle trial

**Root assigns GUI ownership. Preparation worker did not use GUI.**
Failed media01–03 remain intact. No repo/upload/production adoption or savestate.

CUE: `{O/e['cue_name']}`

BIN SHA256 `{e['expected_image_sha256']}`.
CUE SHA256 `{csha}`.
Core `{e['resident_template_sha256']}`;
index-bound core `{e['resident_bound_sha256']}`.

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
'''
items=[('lpr.record','Record'),('lpr.source_steps','Source updates'),('lpr.bound','Bound'),('lpr.fault','Runtime fault'),('custom_active','Custom active'),('trial_fault','Trial fault'),('rrd.generation','Selected generation'),('rrd.session','Custom native session'),('rrd.bank','Current own VAB ID'),('rrd.seq_closed','Old sequence closed'),('rrd.vab_deferred','VAB Close deferred'),('rrd.vab_closed','VAB Close acknowledged'),('rrd.fault','RRD fault'),('rra.consumed','Certified KON consumed'),('rra.releases','Natural releases'),('rra.errors','RR0 errors'),('rra.dirty_mask','Dirty physical reader mask'),('rra.pinned','RRA pin'),('rra.failed','RRA failed'),('rra.unknown_force','Unknown lifetime'),('player.selected.pinned','Selected pin'),('native.seq_context','Own native context pointer'),('rbg.pending_mask','Generic pending banks'),('rbg.faults','Generic faults'),('rbg.producer_fault','Producer fault'),('clock.active','Clock active'),('clock.reason','Clock invalidation reason')]
for n,label in items:head+=f"| {label} | `{f[n]['address_hex']}` | u{8*f[n]['width']} |\n"
head+='\nMAIN diagnostic row (seven OWN u32 values):\n\n| Field | Address |\n|---|---|\n'
for n in ['frames','pending_calls','ready_calls','busy_skips','closed','unpinned','blocked']:head+=f"| {n} | `{f['mainpump.'+n]['address_hex']}` |\n"
head+='''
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
'''
(O/'NORMAL_BOOT_PROTOCOL.md').write_text(head)
print('protocolwritten',csha)
