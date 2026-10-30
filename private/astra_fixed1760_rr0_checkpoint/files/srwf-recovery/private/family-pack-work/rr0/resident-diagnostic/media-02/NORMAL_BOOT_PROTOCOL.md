# Corrected ENVX diagnostic — ONE bounded normal-boot trial

**Verified image; not booted by preparation worker. Root assigns GUI ownership.**
The failed media01 is preserved, not replaced. Only approved narrow read-only
ENVX certificate code changed; original strict native/tail write authority did not.

CUE:
`/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-02/SRWF_RR0_record9_SoundTestNo16_ENVXfix_private.cue`

BIN SHA256 `76094dbf294974149583cda18744c92591f6d52e3bc5bf55ca9b559a243d662c`.
CUE SHA256 `39310c5398bc8c3cb7abe071d701dccd4ca6f7b5d8fe0856f051b8c1893bfb1e`.
Unbound core `98426cc26850d3aa252edc83ef388bf6c89eab2777d0240277e08b4ae688f3d5`;
index-bound core `7e0d844327aa27940cb3bd93119ddf54eaa07c7b0de4f545c93dbf00d7058cdb`.

## Same technical route/bank

Normal displayed **SoundTestNo16 -> cursor15 -> logical7 -> archive7 -> SSrecord9**.
Only archive7 is replaced. All79 other PS payloads, original disk executable,
CDDA/pregap/final gap remain byte-exact. No20/archive16 remains native PS.
Labels remain original PS; this is not a formal song/title mapping.
Expected VB **110704 bytes**, VH **12832 bytes**, `owned-natural-completion-v1`.
Current VAB ID is allocated dynamically; do not assume ID1 is new/unused.

## Finite procedure

1. Genuinely cold boot, no resume/savestate. Verify exact image, pinned DuckStation
   dd4a0eb77/0.1-12442, CPU100%, standard8MiB, SCPH7000 BIOS SHA
   `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`.
   No cheats/debug writes/config transitions/timer changes/extra Flushes.
   Use normal title/options/SoundTest; select No16 and ordinary Play ONCE.
2. **Snapshot A, within10s of visible Play return:** record9, bound1, custom_active1,
   increasing source_steps **strictly greater than100**, runtime/trial/RRD/RRA
   faults0, failed0/unknown0, clock active1/reason0, rbg.bound1/producer_fault0.
   The old failure stopped at EXACT100; an8-tick/66-step snapshot is insufficient.
   If A fails or no normal bind: capture only the small own counters and stop.
   Do not manually retry selection or use a special unused route and call it a
   primary normal-flow pass. Legitimate pending banks are reported, not bypassed.
3. **Snapshot B, after first certified RR0 passage:** continue ordinary playback,
   at most120s TOTAL after confirmed record9 start (suggest B around30–60s).
   First eligible RR0 note starts at source score tick3935, the second at3940.
   Own clock.last_tick >=3935 shows committed source-event progress; require
   **rra.consumed>0 and rra.releases>0**, with fault/error/unknown/drop counts0.
   These are actual certified onset/owned-native natural release observations,
   not merely score timing. If looping resets last_tick before the snapshot,
   positive consumed/release counters still prove the passage; do not invent a
   monotonic score tick across loop boundaries. If these conditions are not
   reached by120s, terminate/report the finite trial, not an unbounded wait.
   rra.forces includes normal non-RR0 gate-offs and is NOT expected0.
4. Ordinary in-game Stop. Let guest run up to5s BEFORE emulator pause inspection.
   Score steps stop; native tail ticks may continue. Verify selected and RRA pins
   reconcile0 after quiet, no new errors/unknown. A loaded native VAB may remain
   after Stop-only because no native VAB Close was requested; that is not a leak
   if ownership/pins are reconciled.
5. Only if clean, ONE ordinary same-No16 replay, at most15s: new native session /
   selected generation, record9 bound progress beyond100 again, error0. If normal
   UI Close/reload occurs, record actual generic native generation/free progress.
   No helper call, flag clear, memory patch or forced allocation substitutes.
6. Ordinary Stop; close without Save State for Resume. Release GUI ownership.
   Root may coldboot unchanged baseline for recovery. Hard fault, stuck pending,
   misroute, native drop, bad audio or early failure terminates qualification.
   This is not production/full65/full-song/audio/WCET acceptance.

Pause only to read bounded own diagnostic values; do not export RAM/state.
Suggested finite snapshots: A (>100updates), B (firstRR0 counters), Stop, replay.
Read error details only on failure, before rollback if still available.

## NEW addresses — never use media01 addresses

All widths/offsets are pinned MIPS offsetof in `counter-addresses.json`.
These own counters moved **-0x40** from media01 due the narrow code-size delta.

| Own counter | Address | Width |
|---|---|---:|
| Record / source updates / tail ticks | `0x80231314` / `0x80231304` / `0x80231300` | u32 |
| Bound / runtime fault | `0x8023131D` / `0x8023131F` | u8 |
| Trial fault / custom active | `0x80234484` / `0x80234488` | u32 |
| Last committed source score tick | `0x802319F0` | u32 |
| RRD fault / current VAB ID | `0x8023475C` / `0x80234740` | u32 |
| RRD generation / native session | `0x80234738` / `0x8023473C` | u32 |
| Certified consumed / natural releases | `0x8023581C` / `0x80235820` | u32 |
| General/force stops / errors | `0x80235824` / `0x80235828` | u32 |
| RRA pinned / failed / unknown | `0x8023582C` / `0x80235831` / `0x80235833` | u8 |
| Selected pin | `0x802316F4` | u8 |
| Generic pending / completed / faults | `0x80235910` / `0x80235924` / `0x80235928` | u32 |
| Generic bound / producer fault | `0x802359AC` / `0x802359AD` | u8 |
| Clock active / reason | `0x80235840` / `0x8023583C` | u8 / u32 |
| Native dropped / stolen | `0x80232930` / `0x80232934` | u32 |
| Strict failure (failure-only) | `0x802329D8` | u8 |
| Strict failed ID / generation (failure-only) | `0x802329CC` / `0x802329D0` | u32 |
| Native fault / unresolved (failure-only) | `0x802344C0` / `0x8023293B` | u8 |

Strict reason:1exhausted,2on,3unresolved,4off,5control,6counterlimit.
No fault is expected in this corrected trial; capture the specific branch rather
than infer capacity, clock failure or native bank poison from bound0 alone.

## Verified packaging/model evidence

5958 explicitly owned changed sectors, full raw readback against reconstructed
patchmap; outside map original. Same bank/BGM bytes, same34 native hook locations
and160 index words, same wrapper38912bytes and core229376bytes, same extents:
wrapper LBA214264..214283, core214283..214395;18blank sectors/finalgap preserved.
`loader-tests.json`:19 exact-wrapper cases PASS,34+160 stores on success,0/0 for
faults; no accelerated copy/no load hazards. `baseline-delta-summary.json` pins
scope. Separate corrected39 native lifecycle and dynamicENVX tests pass locally.
These models do not replace actual pinned-core normalboot/decoder/audio tests.
