# RR0 CPU-max read-only clock audit — bounded pass, not adopted

2026-10-30 UTC. Parent task: `simplify_rr0_clock_bound`.

## Useful result

RR0's eight-SPU-sample warmup does **not mathematically require a timer2 ownership
lease, a timer MODE read, an IRQ, a fixed /8 mode, or a maximum observation gap**.
A distinct opt-in candidate credits each pair of fresh ordered low16 COUNT reads:

```c
current > previous ? (current - previous - 1u) / 768u : 0u
```

This uses the maximum possible timer2 rate at the pinned CPU100% configuration,
not the /8 rate. Old `/96` is unsafe for an unowned timer: an undivided delta769
would claim8 samples after only769 master ticks, barely one sample. This candidate
needs delta6145 to earn8 in one interval. CPU-max conversion is deliberately much
slower when the timer happens to use /8.

This is a **scoped safety result, not an exhaustive application writer proof**.
The caller still supplies a qualified configuration/run continuity domain. That
identity need not be an exclusive timer lease, but it must reject unknown forward
COUNT writers, mismatched/reloaded state, or unverified clock-unit changes. No
claim is made about external cheats, debugger writes or arbitrary host mutation.

## Why wraps, ordinary resets and stop do not make time

Let I be the number of actual positive timer increments between observations and
D the sum of all downward discontinuities, including 16-bit wraps. For an exactly
observed counter, `current - previous = I - D <= I`. Under the pinned timer2
maximum rate, I is at most elapsed master ticks. Discarding negative differences,
subtracting one extra count, flooring /768, then summing interval floors cannot
exceed elapsed whole SPU samples. Multiple missed wraps only discard time. A zero
reset followed by a higher observation does not defeat the bound: the intervening
rise still required real increments. Downward means relative to the instantaneous
counter at the write, not necessarily relative to the preceding sampled value.

Timer2 /1, /8, stopped sync modes, ordinary target resets and MODE writes which
reset COUNT to0 cannot accelerate this model. The counter can remain stationary,
or reset too often to earn credit, forever. That is a genuine **liveness risk**:
ENDX alone must not override a failed warmup; retain the native owner and bank
until the existing explicit force path succeeds. Never infer time from a callback,
nominal60Hz, elapsed host wall-clock, ENDX alone, or a downward observation.

## Pinned official source facts and boundary caveat

Existing private official files and hashes remain under `../private-official-source/`
and `../official-source-provenance.json`, pinned DuckStation revision `dd4a0eb77`.
Additional read-only GitHub source metadata (no new vendored source or executable)
is `extra-official-provenance.json`.

- `system.h:98`: master clock is44100*768; `spu.cpp:72,1709..1727`: SPU samples
  use768 master ticks at CPU100%. Host audio resampling/backend delay is not the
  emulated SPU sample count and is not certified by this result.
- `timers.cpp:371..395`: timer2 adds system ticks or system ticks/8; neither mode
  uses GPU clocks. `416..453,469..473` give synchronized COUNT read semantics.
- `timers.cpp:570..578`: timer2 clock source selects /1 or /8 and a MODE write
  resets COUNT=0. `634..640`: sync0/3 stops; sync1/2 free-runs. Unknown ordinary
  mode therefore affects precision/liveness, not the maximum-rate safety bound.
- `timers.cpp:476..485`: MODE reads clear reached-target/overflow flags. This
  candidate performs **no MODE reads**, and no timer or interrupt writes.
- Read-visible state matters: `GetReadCounter` returns TARGET when
  `counting_delay==2`; a TARGET-only write changes TARGET without clearing that
  delay. It is not enough to reason only about stored `cs.counter`. The known
  SetRCnt APIs below clear MODE (and hence the hold) *before* TARGET, avoiding
  this issue. An arbitrary direct TARGET-only writer is not qualified by this
  audit. A same-timestamp synthetic register call could create a forward read
  alias; that is **not an established real CPU counterexample**. Pinned bus
  timer reads cost2 ticks after the read, and interpreted/recompiled instructions
  account at least1 tick each, but this pass did not execute the complete core
  to prove all direct-write timing combinations. Do not generalize the qualified
  API case into an unrestricted target-write proof.
- CPU overclock handling unscales both timer and SPU clocks in the pinned source;
  overclock does not automatically imply a faster timer relative to SPU. This
  audit nevertheless retains CPU100% and run/config continuity as its tested
  scope. Savestate/rewind/config reload is not certified; invalidate/rebaseline.

## Authenticated actual native and BIOS APIs

`test_original_apis.py` reads the already local originals, validates their hashes,
and interprets their actual helper instructions in the existing synthetic MIPS
memory model. It emits only effects/addresses/hashes, never game/BIOS bytes.

- F executable SHA256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
  SetRCnt `0x8010F73C`: MODE=0, TARGET=a1, generated MODE; **no forward COUNT
  write**. GetRCnt `0x8010F7D8`: read-only. ResetRCnt `0x8010F874`: COUNT=0.
  Indices0..2 accepted; index3 count/config rejected.
- Local SCPH7000 BIOS SHA256
  `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`.
  B0 table ROM offsets `0x1037C..0x1038C` identify Set/Get/Start/Stop/Reset entries.
  Relocated SetRCnt entry `0x15F8` (ROM `0x110F8`) has the same safe write order
  at ROM `0x1112C`, `0x11134`, `0x1119C`; Reset entry `0x175C` zeros COUNT at ROM
  `0x11284`. Get entry `0x16AC` is read-only. These are checked API bodies, not
  an exhaustive BIOS code writer census.
- 272 synthetic executions pass across both images, four indices, eight mode
  arguments, and target0/1/0x3456/0xFFFF, plus read/reset. Memory effects, not
  cycle-accurate MMIO or IRQ delivery, were checked.

Fresh `fresh-main-census.json` exactly matches the existing authenticated census:
33 MMIO candidates and21 selected direct-helper calls. Known timer2 touches are
ResetRCnt at the native alternative sound setup and game reset callsites;
SetRCnt at the alternative sound setup. Those API bodies only zero/reset COUNT.
However, the linear census loses constants at branches/calls, lacks a reachable
CFG/ABI proof, trusts initial pointers only as candidates, and does not cover
loaded overlays, arbitrary indirect/computed stores or runtime-generated code.
**No arbitrary forward COUNT write was found among the identified candidates;
absence of all such writes across the running application is NOT established.**
The next writer audit should target computed uses of base global `0x80145158`,
loaded overlays/BIOS transitions and any candidate instrumentation, not claim
that a timer is unused or take ownership merely to read it.

## Isolated minimal candidate and verification

Only this new `cpu-max-clock/` directory was authored. Parent helpers, their
integration plan/status, frozen/published material, media and production sources
remain unchanged. New enum source3 (`RRN_TIMER2_CPU_MAX`) and new arithmetic
function are opt-in; source1/HBlank and source2/owned-/8 semantics remain intact.
All identity, exact post-Flush witness, native/shadow ownership, own pending
KON/KOFF, ENDX, bank/sample certificate, failure, explicit force and acknowledgement
guards are unchanged. The arithmetic **does not authenticate any of those facts**.

Passing checks:

- 983,040 boundary pairs; 240,000 variable /1-/8/stop/downward-write intervals;
  240,000 accumulated observations; 48 all-voice source3 natural-gate cases.
- Existing 508,752 timer1 equivalence,131,072 source2 timer2,170 lifecycle groups
  and48 source2 natural gates pass against the candidate.
- Host C99 `-Wall -Wextra -Werror`; pinned MIPS-I build and opcode scan pass:
  2444 text bytes, zero data/bss/undefined symbols,599 executable words.
- 272 authenticated API executions and fresh census equality pass.

Reproduce from workspace root:

```sh
D=srwf-recovery/private/family-pack-work/rr0/cpu-max-clock
cc -std=c99 -Wall -Wextra -Werror -shared -fPIC -O2 "$D/rr0_natural.c" -o "$D/librr0_natural.so"
PYTHONPATH=srwf-recovery/private/family-pack-work/rr0 python "$D/test_rr0_natural.py"
python "$D/test_cpu_max.py"
python "$D/test_original_apis.py"
# build_rr0_object.py requires a fresh --out directory:
python "$D/build_rr0_object.py" --out "$D/mips-object-recheck"
```

## Exact blocked target / status

**Status: PASS_SCOPED_CLOCK_SIMPLIFICATION; UNCONNECTED; NOT ADOPTED.**

A timer lease is not a mathematical dependency for the proposed warmup under the
stated read-visible maximum-rate and writer preconditions. It should not be added
solely because fast LFO previously planned one. Adoption is still blocked by:

1. A bounded justified qualification of the actual supported software-writer/run
   domain (not a universal external-cheat proof). Current census is insufficient
   to close all overlay/indirect paths, and direct TARGET-only writes are not
   qualified here.
2. The exact ordinary post-Flush KON-consumption producer; zero pending bits
   alone are not a witness.
3. The native ENDX/effective-release, cancel/pause/Stop/Close and held-bank-lifetime
   adapter and its instruction-level integration tests, including stationary
   counter liveness and failure retention.

No GUI/prod connection, actual timer/MMIO access, physical timing acceptance,
listening acceptance, runtime audio certificate, IRQ installation, software
installation, publication or external game/BIOS upload was performed.
