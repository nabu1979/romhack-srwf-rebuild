**2026-10-30 flag correction:** This version supersedes only the incorrect flag-clear expectation in `NORMAL_BOOT_PROTOCOL.md`. The frozen original document/image/source inventory is preserved. See `PROTOCOL_ERRATUM_FLAGS20.md`.

# Media03 — CORRECTED flag20 protocol / normal fade / re-Play / native cue

**Root assigns GUI ownership. No GUI was used by preparation worker.**
One root-authorized private image; failed media01/02 remain intact. No production
adoption, repo/upload, savestate, debug writes or extra Flush/timer changes.

CUE:
`/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-03/SRWF_RR0_record9_SoundTestNo16_quietfix_private.cue`

BIN SHA256 `0d6618ae81381cf50129362d620656eed39c475b3e35bb256b04fc9462d0e445`.
CUE SHA256 `b36320cf8662de73286c3208c4fa2db0433a2f2af9291178da4c986bc93eaf6e`.
Core `71e6e2a210fbc4c85236896b5c55f0c9f97e6488ffc6c676fa29e138fa13e864`;
index-bound core `96c997880172932c218ec89c601d5f51318883fa52a29b3534103c7b3c266cb8`.

## Important correction to the old protocol

Original SoundTest **Stop is a fade to volume0**, not immediate native
Stop/Close/free. Original MAIN+native ramps finish at state0x81 with the source
still bound/playing silently. Continued source updates/pins are NOT a missed
input or leak. Do not press Stop again to make counters halt. Media02's real
SE-reassignment errors were a separate defect, now fixed with retained-WAIT and
positive CURRENT-epoch OFF/8samples/ENVX0 physical quiet proof. No foreign writes,
new hooks/timer/IRQ or game-wide force-stop policy were introduced.

## Exact route and bank

Only **No16 -> cursor15 -> logical7 -> archive7 -> SSrecord9** is replaced.
No17 -> logical17/archive17 is ORIGINAL native PS content in this image.
All79 unselected payloads, original disk executable and CDDA/finalgap are exact.
No formal title/music mapping is claimed. Expected selected VB110704/VH12832bytes,
`owned-natural-completion-v1`; native VAB ID/address are dynamic, not assumed1.

## One finite normal-flow procedure

Use ordinary UI/control mapping, no special route or repeated-action workaround.
Observation bounds count guest-running time; short pauses may read ONLY the
bounded own counters. Suggested snapshots: playback, faded, replay, nativecue.

1. **Coldboot/Play:** verify pinned DuckStation dd4a0eb77/0.1-12442, CPU100%,
   standard8MiB, original SCPH7000 BIOS SHA
   `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`;
   no resume/state/config transition/cheats. Normal title/options -> No16 ->
   Play ONCE. Within10s after visible Play return: record9/bound1/custom_active1,
   source_steps>100 and increasing, every fault/error/failed/unknown/drop0;
   clock active1/reason0, generic bound1/producer_fault0.
2. **RR0 passage:** ordinary playback up to60s after confirmed record9 start.
   Require certified consumed>0 AND natural releases>0/error0, passing first
   eligible scoretick3935 (last_tick can be read; loop resets are normal).
   Force/general stop counts need not0. Capture/listen only as root assigned.
3. **ONE Stop/fade:** choose ordinary Stop action ONCE. Run up to10s; verify native
   BGM state0x83 ->0x81 and OWN native context volumes(+0x5C/+0x5E) become0,
   retained rampflag0x20 is expected (do NOT require clearing), audible fade if monitored, all fault/error/unknown0.
   **Source may keep advancing, bound/pins/loaded bank may remain1 by design.**
   Do not demand unpin/free here and DO NOT repeat Stop based on counter progress.
   The configured control master fields are not the live context fade volumes.
4. **ONE same-cue re-Play:** press ordinary Play once on No16. Up to20s for normal
   queued close/load/Play, no manual retry. Require a NEW custom session and
   selected generation, record9/bound1/custom_active1, >100 MORE source updates
   from the new-start snapshot, faults0. Rebinding requires prior owned lifetime
   reconciliation; a reused same VAB ID is normal. Generic native generation/free
   counters need not increment on the distinct owned-RRD free path. Record actual
   bank/session/generation transitions; do not infer a leak from ID reuse alone.
5. **ONE Next+Play native cue:** move Next once to displayed No17 and press Play
   once. Up to30s, no repeat or bypass. Require original native audio/progress,
   custom_active0/lpr.bound0 and old selected/RRA pins0, no error/unknown/pending
   bank hold. This exercises actual old-RRD Close/reload/native-route flow.
   `lpr.record` may remain historical9; it is NOT the native cue number.
   Source_steps should stop once custom dispatch is off; native-tail ticks continue.
6. Close DuckStation with Save State for Resume unchecked; release ownership.
   Root may coldboot unchanged baseline. No extra in-game Stop is needed here.

Any fault, failed admission, stuck queued/pending load, misroute, unexpected drop,
bad audio or observation timeout terminates this trial. Capture failure-only
own fields BEFORE rollback if possible; never reopen/retry just to fill evidence.
No broad RAM export, state snapshot, memory patch, forced lifecycle or helper call.

## NEW71e6 own addresses — not media02 addresses

Exact width/offsetof proof: `counter-addresses.json`. Read individual fields only.

| Counter | Address | Width |
|---|---|---:|
| Record / source updates / tail ticks | `0x80231B64` / `0x80231B54` / `0x80231B50` | u32 |
| Bound / runtime fault | `0x80231B6D` / `0x80231B6F` | u8 |
| Trial fault / custom active | `0x80234CD4` / `0x80234CD8` | u32 |
| Last committed source score tick | `0x80232240` | u32 |
| RRD generation / native session / own VAB ID | `0x80234F88` / `0x80234F8C` / `0x80234F90` | u32 |
| RRD fault / stop_requested | `0x80234FAC` / `0x80234FB0` | u32 |
| Certified consumed / natural releases / errors | `0x8023606C` / `0x80236070` / `0x80236078` | u32 |
| RRA pin / failed / unknown | `0x8023607C` / `0x80236081` / `0x80236083` | u8 |
| Selected pin | `0x80231F44` | u8 |
| Generic pending / faults | `0x80236160` / `0x80236178` | u32 |
| Generic bound / producer fault | `0x802361FC` / `0x802361FD` | u8 |
| Clock active / reason | `0x80236090` / `0x8023608C` | u8 / u32 |
| Current OWN native context pointer | `0x80234D00` | u32 |
| Strict reason / failedID / nativefault (failure-only) | `0x80233228` / `0x8023321C` / `0x80234D10` | u8/u32/u8 |

Native BGM state byte is `0x8014596B`. While custom_active1, read the verified OWN
native context pointer above, then individual context halfwords+0x5C/+0x5E and
flags u32+0x98; optional delta+0x48/+0x4A, total+0x9C/elapsed+0xA0 if a fade fails.
Do not follow the stale old custom context after native No17 takes over.

## Packaging/model gates already passed

Core233472bytes occupies LBA214283..214397; wrapper38912bytes uses214264..214283
(code/data3096bytes).16 verified blank sectors/finalgap/CDDA remain untouched.
5960 explicitly owned changed sectors fully read back; outside map original.
Same bank/BGM bytes,34 original hook locations+160index words; only two reviewed
code objects/dependent linked addresses change. Exact loader19cases pass (success
34+160 stores; faults0/0; no acceleration/load hazards). New18 focused native reuse
cases, dynamicENVX and all39 native lifecycle regressions pass; independent host/
ASan/UB checks pass. These do NOT replace this actual normalboot/lifecycle/audio
trial or establish full65/full-song/WCET/production acceptance.
