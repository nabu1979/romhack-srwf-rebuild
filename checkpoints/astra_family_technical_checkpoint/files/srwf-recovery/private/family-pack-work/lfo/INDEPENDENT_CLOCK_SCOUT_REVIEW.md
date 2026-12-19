# Independent review: disposable timer2 latency scout

2026-10-30 UTC. Local code/source review only. No emulator interaction, hook
installation, media change, RAM export, savestate, or external publication.

## Decision

**GO for the bounded clock-only scout described below, after the finite linked
candidate checks pass. Not GO to install the existing Python IRQ fixture as-is,
not production approval, and not an absolute-clock/audio acceptance.**

No gameplay-wide proof of a spare counter is required for this disposable
experiment. Conversely, an empty IRQ6 callback is only an immediate conflict
check, not proof of timer2 vacancy. Keep a distinct candidate, one cold-boot
acquisition, terminal stop, no reacquisition, no saves, and verified cold-boot
return to the unchanged original/accepted baseline. Preserve native CD/SE/voice.

### Reviewed refinement at01:00UTC (supersedes the earlier stop/rearm detail)

Use owned **MODE0x201** as the halted preparation and terminal mode. Pinned
`timers.cpp:633..640`, SHA256
`f6f15327b36879b8d5e6a6bc721db0f6e6443a192f0a92c9f406b972e0d2778e`,
sets timer2 counting disabled for sync-enabled mode0. The MODE write first
synchronizes elapsed ticks and preserves reached flags. Therefore each rearm is
`halt0x201 -> read retained flags -> reject ANY overflow -> start0x210`.
The halted read includes overflow occurring between the endpoint and halt.
Discard reached flags only at the initial acquired arm. This closes the
clear-then-reset overflow race of counter-running0x200 without needing an
unmeasured WCET assumption. Update every prepared/quiesced mode check, not only
the setup constant.

An IRQ self-fault must make **no native/BIOS calls**. Invalidate RAM first, then
halt/ack only with continuing ownership; retaining an inert own callback until
an already-audited eligible main-context guard or full cold boot is acceptable
for this disposable scout. Deferred cleanup must remain possible after terminal
invalidation. Do not invent a polling hook. Actual proof is active0, stable
service aggregates and harmless late callback behavior; claim callback-pointer
absence only if eligible cleanup really executes. Main guards inspect current
SR before deciding whether a matched Enter/Exit pair and registrar cleanup are
permitted. Lost owner/configuration means RAM-only abort and cold boot; unknown
foreign hardware is not thereby proven quiescent.

The initial candidate may measure **only entry and its own scout endpoint**.
This can reject feasibility but cannot accept later pitch-store/live/tail
latency. Full prospective-pitch measurements below are a later gated step,
not permission to introduce a pitch leaf or native shadow mutation now.
Entry COUNT already includes this candidate's veneer, ownership checks and read
overhead. A bound violation rejects this measured candidate/route, not every
possible optimized IRQ implementation. Scout endpoint statistics are not a
numerical bound on a future different live/tail path or a universal WCET.

## A useful clock-only simplification

The proposed repeated **one-shot**, divide-by-eight interval is suitable for
measuring native IRQ delay without modulo-wrap alias:

- TARGET = 0x3000 (12,288 timer ticks = 128 output samples at the pinned CPU100%
  clock). Arm MODE = **0x210**: /8, IRQ at target, one-shot pulse, no target reset,
  no overflow IRQ. Do NOT use reset-at-target 0x218 or 0x258: those would hide
  complete intervals of delay. MODE0x200 disables this timer's IRQ generation
  but does not freeze its counter.
- A MODE write resets COUNT and the one-shot IRQ state. It does **not** clear
  reached-target/overflow flags in the pinned implementation. Explicit owned
  flag clearing is therefore part of initialization/rearming, not implicit.
- While the timer lease remains ours, bracket COUNT with MODE reads:
  `m0 = MODE; c = COUNT; m1 = MODE`. OR the overflow flags from both reads.
  **Any overflow is terminal**; do not unwrap, infer one wrap, or subtract it.
  The sticky bit need not count wraps: one or many both reject. COUNT below
  TARGET at a due callback is also a failure, not negative/unsigned lateness.
- Both MODE samples must have `(mode & 0x3ff) == 0x210`; a mismatch means
  configuration ownership is lost and only RAM invalidation is permitted.
  Stop immediately on a first-read mismatch rather than proceeding with more
  destructive reads. The entry bracket must also witness target bit0x0800 in
  either sample. Do not require that flag again at the endpoint: entry consumed
  it. Test overflow/target changes at each individual bracket boundary.
- MODE reads intentionally clear OUR reached flags. They are not passive
  observations and must never be used to snapshot an unknown owner. No frontend
  debugger MODE reads. The operator reads only bounded, authored RAM aggregates.
- Every intermediate bracket must propagate overflow into a sticky own fault;
  a later MODE read must not erase an earlier observed failure.

This differs deliberately from the prior no-MODE-read policy. It is justified
only after the owned disposable configuration has been established and while
ownership is still valid. Document it in the candidate plan and write allowlist.

### Concrete ordering

1. Under the verified native exclusion, mark the single attempt; authenticate
   code/preimages, callback table/function pointers, original VBlank sound mode,
   empty IRQ6 callback, disabled soft/hardware mask6, and no pending6. Check the
   same immediate conflicts again before mutation. Conflict means no timer write.
2. Register our callback through the authenticated native registrar, then check
   callback and mask postconditions **before any timer write**. Preserve native
   API semantics; the registrar temporarily masks all IRQs but must preserve all
   foreign final bits. Do not invent an alternative broad mask/ack sequence.
3. With callback identity and configured lease proven ours: MODE=0x200; TARGET=
   0x3000; consume/discard old reached flags once as explicit initialization;
   clear only own pending6 if needed; initialize own diagnostics/generation;
   MODE=0x210 last. This final MODE write defines the interval's zero point.
4. Native dispatcher acknowledges IRQ6 before entry. The callback checks active
   generation/ownership first, then measures entry and the late endpoint with
   the overflow-bracket rule. No BIOS critical syscall, nested IRQ enable, console
   output, score decoder, extra Flush, or SPU/native voice-state write.
5. If continuing, perform bounded own diagnostic updates, then disable/reset via
   MODE=0x200, clear own flags deliberately, and MODE=0x210 last. Keep TARGET fixed.
   Do not clear pending after rearm. Rearm runs under the existing IRQ exclusion;
   no ownership check-to-write race or blocking operation is allowed.
6. On terminal stop, invalidate the RAM capability first. If callback/configuration
   ownership is still positively ours, MODE=0x200, clear only own pending6, then
   unregister only our callback. If ownership is already lost, **RAM disable
   only**: do not write timer, pending, masks, or foreign callback. No stale restore.
   Known native takeover hooks must stop us *before* native changes the resource.

No step assumes MODE0x200 restores the prior timer state. Full guest shutdown
and a fresh baseline boot are the rollback boundary.

## Concrete scaffold defect: must not be ported

At review time `irq_fixture.py:terminal/shutdown` unconditionally writes its
mode model to0x200 and clears pending6; only unregister is identity-gated.
Reproduction: acquire; replace TABLE+24 with0x80012340; set mode0x258/pending0x40;
shutdown produces mode0x200/pending0 while preserving the foreign callback.
This violates the lost-owner rule. Historical
`repo/private/timer-heartbeat-linked/link_codegen.py:stop` checks its callback
identity before timer writes and is the better starting envelope.

Required finite regressions: already-lost callback at stop/fault; native
pre-takeover configuration guard; no writes on failed registration; repeated
stop; pending own interrupt at stop; late callback after stop; no reacquisition;
all foreign pending/mask/callback preservation. A callback identity check alone
cannot detect an unguarded direct timer writer; retain that bounded-route limit.

## What to measure, and what the scout cannot establish

Record bounded aggregate counts, explicit fault reason and maxima/histograms:

- callback entry delay `COUNT - 0x3000`, only with valid brackets;
- delay at the **prospective pitch-store endpoint**, not entry alone;
- complete callback duration / bounded post-endpoint and rearm overhead;
- overflow, unexpected early entry, ownership loss, stop/late-entry counts;
- native/custom busy workload identity and completed route/transition markers.

For a no-SPU candidate, a linked leaf may run only against wholly authored RAM
fixture records/shadows/masks and a RAM sink. Include both live and strict-tail
paths, all veneers and marker cost; do not update native voice records to mimic
pitch. RAM-sink timing is an estimate, not the real SPU MMIO-store cost. An empty
callback can establish native blocking but cannot qualify the full pitch path.

The existing 96-tick lateness allowance and 96-tick programming lead are
**synthetic**, not measured acceptance limits. The linked leaf uses467–468 live
and879–880 tail fixture instructions, excluding a real IRQ veneer. Declare
exploratory/quality limits explicitly; never silently turn the measured maximum
into a pass threshold. A proven excessive entry or endpoint delay can reject the
architecture before any pitch writes. A low measured value is only a go/no-go
input for the next candidate.

For this exploratory scout,96ticks can be an exceedance statistic rather than
a musical pass limit. Declare its finite service/route budget before build, and
terminate on overflow, lost owner/configuration, or invalid early entry. A
separate `delay >= 0x3000` cutoff may explicitly reject delay of an entire
additional half-period; it does not approve every smaller delay.

Rearming from service time resets the origin and accumulates delivery/work delay.
Thus this scout does NOT prove fixed128-sample edge cadence, free-running source
phase, monotonic elapsed clock, or final moving-TARGET programming lead. It may
measure/reject feasibility; the intended absolute-deadline implementation must
subsequently get its own clock/lead/timing qualification. Preserve this distinction
rather than calling the scout an audio clock. The old timer1 lower-bound helper
is not an upper-bound/no-wrap certificate.

## Minimal executable and observed acceptance gates

Before activation: current resident layout/loader contract and every hook
preimage authenticated; selected BIOS/critical/registrar contract reused only
where still applicable; actual MIPS IRQ veneer preserves GPR/HI/LO, GP/SP and
interrupt state; callback/stop obey write allowlists; overflow brackets and
rearm/stop order instruction-tested at count/overflow boundaries. Include an
explicit finite self-stop route so normal title return need not happen to call
a native terminal hook. A self-stop proves that terminal path; it does not prove
that every native lifecycle hook was exercised.

Actual run: pinned standard DuckStation/8MiB/CPU100%, no emulator modification;
representative native plus existing custom workload, not idle title only;
retain native progress and audio; stop on first declared fault; positively
observe terminal state and stable diagnostic service count over further guest
progress. Own callback may remain inert under the refined IRQ-safe stop contract
above; pointer removal must be observed separately before it is claimed.
Frontend power-off alone is not guest-stop
proof. Then verify unchanged baseline cold boot. Only own aggregate RAM read on
screen is needed; no dump, export, state, raw trace, or user audition is required.

## Evidence already present (not rerun as a new runtime claim)

- `generated-leaf/leaf-report.json`:7512 leaf/predicate checks and4608 original
  Flush instruction executions, covering24 voices, dirty-bit combinations,
  pending masks, stale identities and no nonpitch/native trigger replay.
- `generated-mips-leaf-v2/mips-test-report.json`:53 linked MIPS-I cases; all24
  live/tail positions, five stale cases, no modeled load-delay hazards. No real
  IRQ veneer or timing.
- `generated-mips-irq-fixture/irq-test-report-v2.json`:127 synthetic cases,
  including1152 exact synthetic edges at96 sub-sample phases; original dispatch
  order0/2/3/6, declared callback costs, old pending/publication invalidation,
  terminal/no-reacquire and first-phase/idle-clock bridges. Timer, BIOS, costs and
  foreign callback bodies are modeled. Lost-owner timer teardown was not covered.
-18 cadence/deadline unit tests passed again during this review. No actual timing
  or audio was measured here.
- Historical runtime witness:
  `repo/private/timer-heartbeat-linked/RUNTIME_OBSERVATIONS.md` establishes only
  its isolated title/attract/Start-return route and baseline restoration, not
  guest terminal stop or current candidate timing.

Pinned primary-source semantics were inspected locally in authenticated
`../rr0/private-official-source/timers.cpp` (mode/count/status and IRQ handling)
and `spu.cpp` (pending sample generation before live voice-register writes),
with provenance in `../rr0/official-source-provenance.json`, revision dd4a0eb77.

## Production ownership strategy remaining

Do not promote a disposable timer borrow into arbitrary-session restoration.
Keep timer0/1 untouched. A credible production strategy is a session-long lease
acquired at a positively defined native initialization boundary, using current
pre-takeover guards and a write-tracked configuration owner; native owner wins
terminally. Never restore unknown MODE/COUNT/phase or reacquire by seeing a null
callback. Define how native takeover affects fast-LFO feature availability
rather than silently marking the song fully supported.

Close production claims with a bounded relevant gameplay/transition coverage
matrix, specific identified writer/overlay review and actual takeover tests;
no impossible global formal proof is demanded, but unknown indirect/direct
writers remain a stated residual risk, not an eliminated one. The full source
phase clock, post-ordinary-Flush onset witness, release-tail admission/overlap,
pause/stop/SE contention, actual pitch-store latency/audio, common regression
and65-song layout/build checks remain separate gates before fast-LFO completion.

## Final source-bundle review at01:07UTC

**GO for the isolated actual clock scout using the reviewed current composition;
no additional concrete source defect found. Runtime results remain pending.**
This supersedes the earlier implementation prerequisite concerning unconditional
legacy `irq_fixture.py` stop: the new `clock-scout/scout_codegen.py` has the
required identity/config-gated paths. The old fixture need not be installed or
reused.

Reviewed current source SHA256:
`4d06e8baaf49ffbaa34a0086ba85613bf14124b9843b69682bf44f4417b03d5c`.
Reviewed composed resident SHA256:
`09e4a27682724e47b7080ab6204904710b3876e72d88cf494ae10dd79c36a29b`.
Scout append SHA256:
`e358e891c766f218a1acc8721e3b7da88e25af1d243e28437fcc300896b88c9d`.
An older generated append is not automatically this candidate: materialized
media must match the reviewed composition, verify postimages, and preserve the
baseline bound prefix.

- `clock-scout/test-report.json`:20 generated-MIPS test groups, including all9
  native guard replays across target/internal/current-IE variants, original
  registrar/dispatcher priority, GPR/HI/LO/SR and modeled load-delay checks,
  acquisition conflicts, owner/config loss, all9 bracket-read overflow
  positions plus endpoint-to-halt overflow, initial flag clearing, masked
  deferred cleanup, inert callback and finite-budget branch. Timer ticks,
  BIOS/native audio initialization and foreign callback bodies remain fixtures.
- `clock-scout/composition-report.json`:19 exact composed-loader model cases;
  387072-byte resident;39 scalar hook stores,160 index words;3172-byte wrapper;
  baseline bound prefix exact, explicit appended code/zero ranges, no modeled
  load hazards, fail-closed loader faults. Main-image direct transfer census
  found no target into any guard's second word. This excludes indirect/overlay
  targets; BIOS I/O, CRC and native init remain stubbed. No media was installed.
- Independently reran a separate1024-combination foreign11-bit pending/mask
  matrix excluding bit6 against the current generated code/original registrar:
  acquire and main stop preserve foreign pending/I_MASK/software mask, and
  remove only own callback. All1024 passed.
- Independent targeted checks passed: nominal one-shot rearm; replaced foreign
  callback causes RAM-only invalidation and zero new timer writes; injected
  overflow at rearm preparation becomes fault5 with MODE0x201/deferred cleanup;
  later inert callback makes no hardware changes.

Current service budget is65536 intervals, not the earlier4096 draft. At exact
128-sample intervals that is about190.22seconds before measured work/delay;
actual service-relative runtime is longer and can terminate earlier on guards
or faults. Budget-branch unit coverage injects services=budget−1; it did not run
65536 physical services. `duration_max=end_count−entry_count` and `post_max`
are interior measured spans, not full callback duration or WCET.

Final runtime acceptance remains exactly the scoped scout: cold boot, current
native/custom route and bounded own RAM aggregates, fault/terminal observation,
no SPU writes, no continuous-phase or musical-quality claim, and verified
unchanged baseline cold boot afterward. No GUI or actual timer work was
performed by this reviewer.

01:12UTC closure: expanded matrix is now **23 groups /163 fixture instances,
zero failures/errors**, same generated scout hash. The transient added-test20
failure was an explicit foreign mutation being attributed to the scout's PC;
its injection now uses the base VM write, while the executed scout write
allowlist remains unchanged. Added coverage includes immediate acquire recheck,
registrar postcondition corruption, two stack alignments/multiple GPR seeds,
and runtime fingerprint refusal. `runtime-media-v2/media-validation.json`
reports saved-byte reread with the exact reviewed FCORE/wrapper hashes and
unchanged baseline files. Code-level GO remains; no additional abstract gate is
required before the already-scoped actual clock measurement.
