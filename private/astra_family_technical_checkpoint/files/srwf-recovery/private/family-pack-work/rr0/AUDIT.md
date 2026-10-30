# Record9 RR0: finite timing gate audit

2026-10-29. New private family-pack work only; published33 and frozen106 are not
modified. No actual-GUI operation, emulator modification, device read/write, RAM/state
export, or media change occurred in this subtask. The parent later authorized
read-only retrieval of exact pinned official source; see the source-backed
addendum below.

## Verified existing candidate

The canonical record9 cache retains conditional gate lowering and a separate
fast force-release policy; it is not an RR0-to-finite-release fit. The two source
plateau one-shots retain normal target sustain until their delayed musical gate.

| Region/key | Target pitch | Decoded frames incl terminal | Sample-silent bound | Required callback gaps | Gate lower bound | Available endpoint displacement |
|---|---:|---:|---:|---:|---:|---:|
| 0 / 36 | 2048 | 4452 | 8904 samples | 15 | 271 ticks | 2121 samples |
| 9 / 60 | 1024 | 3780 | 15120 samples | 23 | 414 ticks | 1785 samples |

These last margins exceed declared H=1470 by651 and315 samples. They are not
measurements. Both physical-timing and audio-accepted fields remain false.
First/steady same-key clusters can extend a specific gate beyond these minima.

The compiler proof assumes P=735 **minimum samples for each successful callback
interval**, and H=1470 maximum relative on/terminal/off endpoint displacement.
`lpr_clock_tick()` adding735 is a software model, not evidence for that premise.
The native VBlank dispatcher and a nominal60Hz field do not independently prove
minimum tail-to-tail separation: per-callback native/custom work can vary.
No new source defect in the lowering arithmetic was found in this audit.

## Exact native facts freshly checked against original bytes

Authenticated `SLPS_017.27` SHA256:
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.

- Native tick Flush precedes custom tail. Events queued at the tail reach the
  next ordinary Flush; busy/reentrant callbacks skip the tail.
- Root-counter COUNT helper `0x8010F7D8..0x8010F810` accepts low16 index<3,
  reads unsigned16 at base+16*index and returns without any stores. Base comes
  from initial-image global`0x80145158`.
- Timer1 COUNT is`0x1F801110`. Original wait/VSync-related code already reads it
  at`0x80102940`, `0x80102950`, `0x80102A58`, `0x80102A6C`.
- Native initializer`0x80103208` writes0x100 through initial pointer
  `0x8012EBA8 -> 0x1F801114` (timer1 MODE). Prior bounded cold-boot observation
  in `repo/private/timer-lifecycle-followup/BOUNDED_IRQ_EXPERIMENT_CANDIDATE.md`
  had confirmed that write; this pass did not repeat the GUI observation.
- Native COUNT reset helper`0x8010F874` can zero timer1. Game reset callsites
  include timer1. COUNT is16-bit, not an unconditionally monotonic timebase.
- Timer MODE reads can clear status flags. Do not poll MODE as a supposedly
  read-only diagnostic. No new timer/IRQ or reconfiguration is proposed here.

## Potential physical-time replacement, not installed

For a **fixed-rate** counter with natural wrap and writes only resetting tozero,
accumulate `max(current - previous, 0)` rather than modulo differences. Ignoring
any downward transition loses time but cannot overestimate elapsed counter
increments, including zero resets. This is a counter-increment bound, **not yet a physical-time bound**: source
inspection below found one-line read staleness that the simple formula omitted.
The corrected physical-time helper below replaces this initial idea. Arbitrary
nonzero writes/rate changes invalidate either argument.

For timer1 this remains gated on:

1. Pinned-emulator/source verification of MODE0x100 clock semantics and COUNT
   read behavior, including current GPU timing ratio to44.1kHz SPU output.
2. A conservative rational lower bound on output samples per observed HBlank;
   no guessed "~60Hz" or rounded735 substitution.
3. Invalidation at known timer1 mode/rate changes; native zero resets are safe
   under the conservative arithmetic. The finite original-image census is not
   proof that all indirect/overlay writers are absent.
4. A source-backed onset/terminal/Flush endpoint bound (or an independently
   witnessed physical endpoint). Replacing P alone does not establish H.
5. Separate native allocator/SE contention and forced-pause/stop audio checks.

A production change would require explicit new source/candidate identities and
regression. This audit does not silently alter the existing pack's timing or
claim its generic objects remain identical after instrumentation.

## Evidence checker and measurement gate

`timing_witness.py` checks finite already-observed SPU-sample timestamps. It
rejects nominal-clock labels, missing KOFF endpoints, nonmonotonic observations,
and unknown RR0 regions. It distinguishes P violations, H violations, insufficient
callback gaps, and a KOFF before observed sample silence. It never sets universal
physical acceptance, even for valid finite witnesses. Seven synthetic tests pass.
The checker does not authenticate caller-provided provenance or record anything.

The exact direct endpoint condition is `sample_silent_sample <= koff_effect_sample`.
For known lengthL and observed on/off callback timestamps t0/t1, endpoint
H is `sample_silent_sample - koff_effect_sample + (t1 - t0) - L`.
Thus both actual endpoint displacement and callback spans can be tested without
mistaking score ticks for physical samples.

An unchanged whole-song mixed WAV can show clipping/dropout/retained tails and
support quality comparison. It **cannot** establish every callback or a KOFF
issued after its voice was already silent. Current local artifacts include only
the pinned executable and mixed captures, not a reviewed per-sample native/SPU
trace. No synthetic timestamp or silent WAV interval is substituted for that
missing observation. The parent's actual unchanged family pack therefore keeps
record9's timing status conditional.


## Source-backed addendum: no new IRQ required for an elapsed lower bound

The parent authorized read-only pinned official source retrieval. Local
`private-official-source/` contains unmodified third-party source and is excluded
from every authored checkpoint. `official-source-provenance.json` records hashes;
`timers.cpp`, `gpu.cpp`, `spu.cpp`, and `system.h` also matched their GitHub content
blob IDs independently. The revision is`dd4a0eb77`, matching the embedded revision
reported for the existing installed executable. This is source/executable
identity evidence, not measured emulator timing.

Primary sources:
- [timers.cpp](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/timers.cpp)
- [gpu.cpp](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/gpu.cpp)
- [spu.cpp](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/spu.cpp)
- [system.h](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/system.h)

Exact reviewed facts (line numbers in locally hashed source):
- Timer1 mode0x100 selects external HBlank counting with synchronization,
  target reset and IRQs disabled. COUNT reads synchronize the GPU as needed and
  return the count; MODE reads clear reached-target/overflow bits. Timer counter
  writes truncate to16bits and mode writes reset tozero.
- GPU read synchronization can leave an uncounted HBlank within the current
  scanline: it forces sync once a scanline is pending. Therefore a COUNT read
  can lag by one edge. Never claim the naive positive-difference sum is exact.
- GPU lines are3413 NTSC or3406 PAL CRTC ticks. The faster source ratio is
 715909/451584 CRTC ticks per master tick. At100% CPU, SPU uses768 master ticks
  per output sample. These constants come from the pinned code, not60Hz.

For two unsigned16 reads a,b under unchanged timer mode and stable GPU timing,
use `q=min(max(b-a-2,0),1024)`. One subtracted count covers read staleness; the
other covers unknown endpoints between HBlank edges. Ignore decreases/wraps and
zero-reset intervals conservatively. A safe integer elapsed-sample bound is:

`floor(((q*3406 - 1)*588)/715909)` for q>0, otherwise0.

The -1 CRTC tick covers rational clock phase. 588=451584/768. Capping q at1024
keeps the largest intermediate below2^31 and only discards elapsed time. All
lost time makes a deadline later, never earlier. A263-count interval gives730
credited samples rather than an invented735. No per-callback minimum is needed.
`physical_clock_bound.py` implements only this pure arithmetic; it does not read
hardware, arm a timer, or modify a driver.

Tests: all65536 initial16bit counters with varied clock/line/read/sample phases,
plus50000 reset/multiple-wrap cases, and boundary/refusal tests pass. Together
with the timing-evidence tests:12 unittest cases. These are formula properties,
not real emulator execution or an observed runtime-clock certificate. Stable
mode/configuration and zero-only external COUNT writes remain caller guards.

### Positive completion could remove P/H, not merely measure them

Pinned SPU facts: register writes synchronize pending audio first. KON/KOFF are
processed at every second output sample. KON initializes a four-sample silent
delay; the first delay sample clears ENDX. Nonrepeating ADPCM end sets ENDX and
forces the voice off. ENDX reads synchronize samples and do not clear the bit.

A later common-driver candidate could retain an RR0 owned lease after musical
gate, wait for the ordinary native Flush to consume its own pending KON, then
establish at least8 conservatively counted SPU samples before trusting ENDX.
For a still-current epoch/lease and a certified nonnoise/nonrepeating sample,
positive ENDX can then witness that same onset's natural completion, excluding
stale pre-KON ENDX. Retire only that owned voice; never write foreign bits or
introduce an extra global Flush. This removes both the assumed callback minimum
and an arbitrary queue-displacement timeout from *natural completion*.

This is an uninstalled design, not an accepted patch. It needs a distinct held
state and polling path, explicit forced-stop/pause/cancel behavior, stale/ABA
invalidation, guarding of all writes/configuration inputs relied upon, sample
bank lifetime tests, and actual unchanged-emulator validation. A timer snapshot
or ENDX=1 alone is not enough. Existing record9 remains conditional, and no
baseline/runtime/pack file was edited by this audit.
