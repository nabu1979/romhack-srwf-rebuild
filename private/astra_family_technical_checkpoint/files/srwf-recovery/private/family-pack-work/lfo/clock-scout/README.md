# Disposable timer2 latency scout — v2 trial closed

2026-10-30. Actual v2 trial and unchanged-baseline return are complete; see
`RUNTIME_RESULT.md` for the startup-only terminal result. **RAM diagnostics only. No pitch leaf, SPU write, score scheduler,
voice ownership change, extra Flush, emulator modification, RAM export,
savestate, or external publication.** This is a feasibility/rejection scout,
not fast-LFO completion or an absolute/source-phase clock.

## Exact scope and provenance

The baseline is the existing five-family `../../build-01` current common driver:
370,688 bytes, SHA256
`e13c88e38a85f3c982368a9857fa620bb3858def1f936871927da6e312dac9fe`.
Its already-bound native index prefix is independently authenticated from the
current contract; the composed scout preserves all 370,688 bound bytes exactly.
Historical v007 addresses, allocator limits and critical-helper symbols are NOT
reused. The current helper is derived from the baseline symbol table.

The exact original EXE SHA256 is
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
All native hook words are read from that input. No reconstructed preimage words
are substituted. Full-input hashes, hook/function hashes, native table pointers,
current loader bounds, patch collisions and the unchanged native audio-init
call are checked before generation.

The 16-KiB append begins immediately after the current baseline. Code occupies
less than 15 KiB; the final 1 KiB is zeroed owned diagnostics/reservation.
Prospective composed size: **387,072 bytes**, below the parent's 530,160-byte
envelope. There are **39 scalar patches**, including the original 20 and all
new guards, below the unchanged 40-patch loader limit. Dry wrapper size is
3,172 bytes, below its unchanged 4,096-byte allocation. No baseline file changes.

The native-first arm wrapper calls original `800FA8B8` once at existing call
site `80053FE4`, preserves all native returned GPR/HI/LO outputs, and resumes
`80053FEC`. A collision with an existing hook is fatal, never overwritten.

The original seven terminal guards are supplemented by native IRQ-table init
`80102CC0` and suspend `801030B0`. Each guard preserves all registers/HI/LO and
replays the authentic displaced pair exactly once. Suspend invalidates before
native INIT/mask changes, so its later resume cannot reacquire the scout. The
resume pointer is authenticated but no extra resume hook is installed. The
linear main-image direct-target census finds no entries into the second words
of these nine pairs; this is **not** an indirect/overlay/global-entry proof.

## Timer contract

Independent review superseding the initial plan is in
`../INDEPENDENT_CLOCK_SCOUT_REVIEW.md` (01:00 UTC refinement).

* One cold-boot acquisition attempt under verified native CPU exclusion.
  Verify native root/table/init/registrar/suspend/resume/MMIO pointers and the
  original VBlank sound mode; require IRQ6 callback empty, both masks disabled
  and no pending6. Recheck immediate conflicts before registration.
* Register IRQ6 using the original native registrar only. Verify its callback
  and full final foreign-mask preservation before any timer write. Registration
  failure performs no timer read/write and does not overwrite a foreign owner.
* Owned initial setup: **MODE `0x201`** (timer2 /8 sync-mode0 halt), TARGET
  `0x3000`, read MODE once to explicitly discard pre-experiment reached flags,
  clear only pending6, initialize own RAM authority, then MODE **`0x210`** last.
* `0x210` is /8, IRQ at target, one-shot pulse, **no reset at target**, no repeat
  and no overflow IRQ. TARGET remains fixed. MODE writes reset COUNT/one-shot
  state but do not clear reached flags. `0x200` disables timer IRQ generation
  but does not halt counting; it is not used as a freeze/restore operation.
* While the native/table/callback/configuration lease is positively ours, read
  MODE–COUNT–MODE. Both low10 MODE values must equal `0x210`. First-read mismatch
  stops before any further timer read. OR both reached flags; **any overflow is
  terminal**, whether one or many wraps. Never infer a wrap count. Entry requires
  target witnessed in either MODE sample and COUNT >= TARGET. Later brackets do
  not require the target flag already consumed by entry.
* Before rearming, write owned halt `0x201`, then read retained flags. This
  catches overflow between the preceding bracket and the halt. Reject overflow;
  only initial acquisition may discard pre-experiment overflow. While halted,
  no elapsed tick can race the clear/start pair. Write `0x210` last; do not ACK
  after rearm. Native dispatcher owns ordinary per-IRQ ACK and priority.

The halt semantics are checked against pinned DuckStation `timers.cpp`
revision `dd4a0eb77`, SHA256
`f6f15327b36879b8d5e6a6bc721db0f6e6443a192f0a92c9f406b972e0d2778e`.
The original source is private external input, not included in this authored set.

## Terminal/ownership envelope

The callback preserves every GPR/HI/LO, native GP/SP and interrupt state. It does
not call native code, BIOS, a critical helper, the decoder, pitch code or Flush.
No nested interrupt enable, busy wait, allocation or console work is added.

Terminal paths invalidate active RAM capability **first**. If native pointers,
callback identity and expected MODE are still positively ours, they halt only
our timer and ACK only pending6. If identity/configuration has been lost, they
invalidate **RAM only forever**: no timer write, pending clear, mask change or
unregister. A first MODE mismatch itself is a destructive observed read; no
additional unknown-owner MODE read follows. Untracked direct timer writers are
a residual risk, not disproved by callback identity.

An IRQ self-stop intentionally leaves an **inert registered callback**. Later
invocations only perform/restores their own stack envelope: service aggregates,
timer and foreign state do not change. `cleanup_pending` survives terminal state.
An existing terminal guard can unregister via the native registrar only when
entered with the verified enabled-main-context SR contract and successful
native exclusion. A masked guard uses no additional native/BIOS calls and
defers cleanup. Failed exclusion also permits only RAM invalidation. A main
cleanup must re-authenticate ownership before unregistering. No guessed polling
hook or IRQ-dispatch reorder has been introduced.

There is **no global timer2-spare proof and no arbitrary hardware-state restore
claim**. No state is saved/restored from an unknown timer owner. Disposable guest
shutdown followed by a fresh unchanged-baseline cold boot is the reset boundary.
Published checkpoints33/106 and family media remain untouched.

## Finite budget and measurement interpretation

The budget is **65,536 serviced callbacks** (about 190.2 nominal seconds before
service/rearm drift), for startup plus one representative custom SoundSelect
route. Stop earlier on overflow, owner/config loss, invalid early/missing-target
entry or endpoint lateness >= `0x3000`. This cutoff rejects this candidate/route;
it is not a proof that every optimized IRQ architecture is impossible.

All diagnostic times are **raw /8 counter ticks**. `COUNT−0x3000` includes the
callback save, ownership checks and read overhead, not just native dispatch.
At pinned100% CPU, 96 ticks correspond to one SPU output sample; a count-derived
delay `d` is quantized to `[d/96,(d+1)/96)` samples, not an exact sample boundary.
The >96-tick counters are exploratory statistics, **not musical pass limits**.

Entry, scout-work endpoint and late-interior brackets are recorded. The endpoint
is the endpoint of this RAM-only scout work, **not a prospective actual pitch
store or the live/tail pitch leaf**. `duration_max = end_count−entry_count` and
`post_max = end_count−endpoint_count` measure interior spans only. They exclude
pre-entry work, final halt/rearm and return restoration; they are neither full
callback duration nor WCET. Those excluded costs and real SPU-store latency need
separate instrumentation before a pitch candidate can be qualified.

Small 8-bin entry/endpoint histograms, maxima, services, terminal reason,
overflow/early/exceedance counts and guard-bit markers are owned RAM scalars.
The finite budget bounds their counts. Native/custom workload identity must be
observed through the existing own baseline scalars and the planned route, not
assumed from a title-screen run. MODE is read only by authored owned code;
frontend debugger reads are restricted to bounded own RAM aggregates.

Rearming relative to service resets the interval origin and accumulates delay.
Thus this scout cannot prove fixed128-sample edges,172Hz LFO delivery, monotonic
elapsed time, source phase, first onset, moving-target lead or audio equivalence.
Observed maxima are not future upper bounds. No instruction count is converted
to time anywhere in these tests.

## Reproduce and evidence boundaries

```sh
cd srwf-recovery/private/family-pack-work/lfo/clock-scout
python build_scout.py --out /absolute/fresh/private-output-directory
python test_scout.py
python validate_composition.py
```

`build_scout.py` writes only its authored append blob, assembly listing and
private native-word provenance; it never writes a combined resident or media.
`validate_composition.py` composes only in memory, then tests the exact loader
copy/publication instructions and failure paths. It does not save the combined
resident/loader. BIOS I/O, CRC and native init are explicitly stubbed there.

`test_scout.py` executes actual generated MIPS, the original native dispatcher,
registrar wrapper/body and displaced guard instructions. Timer/status devices,
foreign callback bodies/costs, initial native state and BIOS endpoints are
explicit synthetic fixtures. The exact native/common busy bodies are NOT timed.
The service-budget terminal branch uses an authored counter injection at
budget−1, not65,536 full guest callbacks. Reports identify exact source/code
hashes and distinguish those limits from the actual instruction execution.

Before runtime: final independent code/test review and root go; a separately
authenticated local technical media build; standard emulator8MiB/CPU100%; the
current custom workload route. During runtime: stop on first declared terminal
condition, observe active0 and stable services during further ordinary progress.
Do not claim callback absent unless actual main cleanup was observed; otherwise
record that the inert pointer persisted until cold boot. Foreign takeover means
abort/coldboot, not a claim that foreign hardware is quiet. Finally cold-boot the
unchanged baseline and verify normal native/custom behavior. At01:11 UTC the root authorized the exact reviewed local media and delegated
sole GUI operation to `/root/complete_family_playback_checks`; runtime results
are recorded separately, not implied by the synthetic reports.
