# ONE bounded normal-boot RR0 diagnostic — root/GUI owner only

**Image verified, not booted. No GUI was used by the preparation worker.**

Open this CUE (not the old family cue):

`/workspace/scratch/879b949cdddc/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-01/SRWF_RR0_record9_SoundTestNo16_private.cue`

BIN SHA256 `8180cce7e85e1ded577e0b0bf3bbaa460434d1a3c95fe305d3a11344756be71b`.
CUE SHA256 `247dab2f84574765b33bf6fb905f794bf547bdc7dd22b6571e1461c49fb2d77b`.
Unbound compiled core `d95582aac360f8b537f6f4ec6bbfcd7a1e18ff4c1f31a3e65248521748820c74`;
index-bound core `85234268e647565831ede08fe88f9cfb624dd448f54a1355784cd9ff7da0ef6a`.

## Mapping — do not use old-family No20

Fresh extraction from authenticated original executable:
**displayed No16 = cursor15 -> logical7 -> archive7 -> NEW SS record9**.
Only archive7 is replaced in this image. All79 other original PS payloads are
byte-exact, including archive16, which appears at No20. Original labels remain
PS labels; this is a technical substitution, not formal musical/title mapping.

Expected source bank: VB **110704 bytes**, VH **12832 bytes**, capability
`owned-natural-completion-v1`. Native VAB ID/address are allocated dynamically;
ID1 is not assumed. Read the verified own `rrd.bank` value (0..15).

## Finite procedure and stop conditions

1. Begin a genuinely cold boot with no resume/save state or previous media state.
   Verify pinned DuckStation `dd4a0eb77`/0.1-12442, CPU100%, standard8MiB and the
   authenticated SCPH7000 BIOS SHA256
   `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`. No cheats, debug writes, hot config/reload or
   timer/IRQ changes. Use normal title/options/SoundTest navigation, not a special
   unused route or RAM cursor edit. The launch/run ID is `0x26103001`.
2. On the normal SoundTest screen select displayed **No16** and press ordinary
   Play once. Allow normal UI progress for up to10s. Primary success requires
   own `lpr.record=9`, `lpr.bound=1`, `custom_active=1`, increasing source_steps,
   and zero runtime/trial/ownership/bank errors. Displayed numbering alone is
   not evidence of record9 admission.
3. If primary Play does not bind9, capture only the bounded own counters below
   and stop/report the exact branch. In particular, a pending native bank Close
   makes Open return-1 until ordinary Flush/quiet plus MAIN cleanup. Do NOT call
   a manually retried selection a primary normal-flow success. No special
   route, extra Flush, timer ownership, memory patch or savestate workaround.
4. If bound, observe/listen/capture at most **120s from confirmed record9 start**.
   Suggested own snapshots: start, about10s, about60s. Expect positive certified
   KON-consumed and natural-release counts by the useful observation window;
   errors/failed/unknown, runtime/trial fault and bank producer fault stay0.
   `rra.forces` includes ordinary non-RR0 musical stops; it need not stay0.
   Do not infer audio equivalence or universal capacity from fault0.
5. Ordinary in-game Stop. Let the guest run for up to5s before pausing to inspect
   (an emulator pause itself stops clock progress). Verify score steps stop,
   native-tail ticks can continue, known force hazards/selected pin reconcile,
   and no error/unknown hold appears. A loaded native VAB may legitimately remain
   registered after Stop-only: no VAB Close was requested. Do not label that a
   leak if `player.selected.pinned=0` and `rra.pinned=0`.
6. If clean, one ordinary same-No16 Play replay, at most15s. Verify a new native
   session/player generation and record9 progress, with no unknown-flag bypass.
   If the game's UI issues Close/reload instead, observe MAIN generation/free
   progress as actually requested. No hidden explicit helper call substitutes.
7. End with ordinary Stop, exit DuckStation with Save State for Resume unchecked,
   and release GUI ownership. Root may then cold-boot the unchanged baseline to
   verify native recovery. Any hard fault, stuck pending bank, misroute, drop,
   early failure or bad audio terminates the diagnostic rather than being waved
   through. This is one bounded trial, not production or full65 adoption.

## Small read-only own counter set

All addresses apply ONLY to this exact compiled core. Full width/offset proof is
`counter-addresses.json` (pinned MIPS offsetof, no runtime read performed).
Read these individual values only; do not export RAM/state or write memory.

| Counter | Address | Width |
|---|---|---:|
| Source record | `0x80231354` | u32 |
| Source updates | `0x80231344` | u32 |
| Native-tail ticks | `0x80231340` | u32 |
| Bound / runtime fault | `0x8023135D` / `0x8023135F` | u8 each |
| Trial fault | `0x802344C4` | u32 |
| Certified KON consumed | `0x8023585C` | u32 |
| Natural native releases | `0x80235860` | u32 |
| Force/general native stops | `0x80235864` | u32 |
| RR0 errors | `0x80235868` | u32 |
| Failed / unknown lifetime | `0x80235871` / `0x80235873` | u8 each |
| Current selected-bank VAB ID | `0x80234780` | u32 |
| RRD generation / native session | `0x80234778` / `0x8023477C` | u32 each |
| Generic bank pending mask | `0x80235950` | u32 |
| Generic completed generations / faults | `0x80235964` / `0x80235968` | u32 each |
| Clock active / invalidation reason | `0x80235880` / `0x8023587C` | u8 / u32 |

The JSON map additionally gives custom_active, actual bank/native generation,
selected pin, drop/stolen counts and bank producer fault. Capture a few snapshots,
not a continuous dump. Global clocks/update counters can persist across replay;
RR0 sidecar counters reset on a new bind. Normal-frame and host seconds never
replace the candidate's actual COUNT/ENDX/KOFF/ENVX authority.

## Packaging/verification evidence

`emission.json`: 5958 explicitly owned changed sectors, all emitted sectors
read back against the independently reconstructed map; unmodified executable,
unselected PS payloads, CDDA/pregap/final gap and original input hashes preserved.
Wrapper38912 bytes occupies LBA214264..214283; core229376 occupies214283..214395.
The remaining18 verified blank sectors and final gap214413 are untouched.
`loader-tests.json`:19 exact-wrapper synthetic instruction cases; successful
34 scalar +160 index stores, all failure paths0 stores. These are not real BIOS,
boot, DMA, audio, timing or WCET acceptance. The actual cold normal route remains
this trial's purpose.
