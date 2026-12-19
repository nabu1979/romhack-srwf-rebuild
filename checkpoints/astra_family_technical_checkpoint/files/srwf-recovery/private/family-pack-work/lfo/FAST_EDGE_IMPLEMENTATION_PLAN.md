# Finite next implementation: owned fast-square pitch edges

Status: **read-only design and pure scheduling helper, not installed or adopted**.
This refines the earlier decision into a specific implementable experiment.
No new500Hz music scheduler, extra global Flush, reserved voice or emulator
change is proposed. The source-score/event scheduler remains the existing
native-tail path. Fast pitch delivery is a distinct optional engine facility.

## 1. Select timer2/IRQ6 as the bounded experiment, not as a proven spare

The recovered native census establishes existing use of all three counters:
timer1 is the HBlank wait clock; timer0 has a mask-enable caller; timer2 has an
alternate original sound owner. Do not repurpose timer0 or timer1.

There is stronger historical evidence for timer2 than an empty callback slot:
`repo/private/timer-heartbeat-linked/RUNTIME_OBSERVATIONS.md` records an
explicitly isolated, previously run timer2/IRQ6 RAM-only heartbeat, through
title, several attract battles and Start-return to title. Its measured ratio
corroborated about501Hz. Its native termination hooks never fired in that route;
terminal stop was model-tested only. It **does not grant new activation authority
or prove gameplay-wide ownership**. Reuse its reviewed ownership envelope and
native hook preimages, not its obsolete resident addresses or accepted-v007
binary prefix.

Fresh original-instruction inspection confirms the dispatcher acknowledges each
selected IRQ before its callback (`80102E58` then `80102E6C`) and visits increasing
IRQ indices. Thus VBlank0 and its native sound callback run **before IRQ6** when
both are pending. CD2/DMA3 may also precede6. A fast leaf cannot assume it
preempts native Flush, original sound work or current custom8/9-step batches.
This is the principal delivery-latency gate, not something a timer target fixes.

## 2. Clock and deadline mechanism

At100% CPU clock, the pinned official emulator has768 system clocks/SPU sample;
timer2's divide-by8 path supplies96 counter ticks/sample. A128-sample square
half-period is therefore **12,288 =0x3000 timer ticks**. This is344.53125 edges/s,
not501 score updates/s. References:
[SPU clock and voice writes](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/spu.cpp),
[timer clock and compare behavior](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/timers.cpp).

Prefer a free-running divide-by8 counter and absolute moving compare targets
(`MODE0x250`: target IRQ/repeat, no target reset). Do not set the next deadline to
`handler_now+128`; that accumulates delivery jitter into LFO-frequency drift.
The next edge is always `previous_deadline+0x3000`; TARGET receives its low16bits.
A COUNT read does not clear reached flags. Do not read MODE. A TARGET at/before
the current counter is unsafe because it may wait a full wrap. Require a proven
programming lead, and boundedly skip/no-write with a diagnostic failure rather
than silently waiting or emitting a burst of obsolete edges.

The pure `edge_target_model.py` validates deadline arithmetic, wrap targets,
explicit latency limits and stale identities. Its default test limit of96ticks
is **synthetic**, not an adopted game timing guarantee. The real limit must be
declared and measured before audio qualification. The timer2 counter wraps in
65,536ticks (~15.48ms); a monotonic software clock requires a proven observation
gap below that interval, plus a safe timer1 COUNT cross-check for anomalous gaps.
Neither modulo subtraction nor a low COUNT by itself proves no missed wrap.

Keep the timer lease a **single cold-boot acquisition**, with terminal shutdown
and no in-session reacquisition. A continuing bounded heartbeat (at most128
samples between service deadlines) supplies clock progress while no fast voice
is active. Voice publications may change; they do not reacquire the IRQ lease.
Unresolvable timer/phase/clock gaps terminate the experiment.

Attach this physical elapsed clock before the first custom song, while all
voices/descriptors are idle. Feed it to source-LFO oscillator advance, not to the
musical tempo-step batching. Do not advance the same high oscillator sometimes
by physical elapsed time and sometimes by nominal735. Host regressions can keep
their explicitly supplied synthetic clock; production clock-supply tests are
separate. This is not a claim to recover the original Saturn physical-slot phase.

## 3. Narrow producer/consumer, not a full-voice refresh

Admit initially only a proved square-PLFO, no-ALFO fast region. Record14's three
used notes are the representative. Compute the two pitch endpoints from the
existing exact source pitch/FNS/LFO arithmetic on the normal control path.
Bends publish new endpoints without resetting the oscillator. The IRQ does not
run source-score decoding, integer division, allocation,24-voice iteration,
envelope, pan, volume, KON/KOFF, ADSR, start address, EON, noise, CD or BIOS work.

Use one bounded mailbox with full generation/allocation-epoch/note/voice identity,
the two validated pitches, current source oscillator state/next edge and a
publication serial. Publish under the same CPU exclusion as the native allocator;
the IRQ never spins waiting for a producer. If a second concurrent fast live or
release-tail voice appears, refuse the one-slot prototype explicitly. Prove the
record14 first/steady overlap including release before that admission; source
note gates alone are insufficient.

**Activation barrier:** a queued own KON is not a sounding-note witness. Keep
fast MMIO disabled until the *ordinary* Flush has consumed the corresponding
pending KON. A transparent wrapper around the existing native Flush call at
`800FA9BC` can call original Flush exactly once, preserve its ABI outputs, and
publish a post-Flush witness while the original busy lock remains held. This
does not move, duplicate or replace Flush. Authenticate its actual instruction
preimage and caller live registers before implementation. Immediately before
activation recheck the full token and current source phase, not the queued-on
phase from a previous60Hz tail.

## 4. Pitch-only commit contract

For a live note, under IRQ/native mutual exclusion, require both existing
`svl_owned` and `svs_owned`; reject auto-update fields at record+30/+42 and any
pending own KON/KOFF. Write only:

1. native shadow `+4` and native record base-pitch `+4`;
2. hardware halfword `0x1F801C04+16*voice`;
3. clear **only** dirty bit0x04, preserving all other dirty bits.

Do not call `svs_apply` in the IRQ: it changes gain/ADSR shadows and dirty bits.
Do not call the broader `owned_commit_model` sink: it can consume KON/KOFF and
other fields. Create a smaller separate pitch-only helper and compare its
composition against original Flush. A later normal Flush must neither restore
a stale pitch nor repeat ADSR/KON. The ordinary60Hz refresh must use the same
physical oscillator time so its pitch shadow cannot disagree with the leaf.

For a released tail, use **the existing `srt_owned_locked` predicate** instead of
a live lease. Preserve record+4=0 and the full captured record snapshot; update
only shadow+4, hardware pitch and dirty bit0x04. A queued KOFF stays owned by
normal Flush. Never clear it in the edge leaf. If native bookkeeping invalidates
the strict tail snapshot, remove the fast-tail entry without writing foreign
state and record that quality limitation. Positive tail silence/retirement is
a separate proof from native state0. This tail path is required: stopping LFO at
musical gate-off would cut modulation during the approximately0.5s fitted tail.

Official DuckStation generates pending voice samples before applying a live
pitch-register write, so the write affects future samples, not already generated
audio. It does not remove guest IRQ/dispatch/write latency. No emulator patch is
needed or permitted for this experiment.

## 5. Ownership, stop and reentrancy gates

Port and retest the historical guards at native alternate sound setup,
sound-stop, reset, shutdown, IRQ6 registration, timer2 configuration and reset.
Validate table pointers, original VBlank sound mode, callback identity, native
soft mask, I_MASK and pending bit before acquisition; registration/readback
precedes any timer write. Preserve foreign pending/mask bits. Native dispatcher
owns per-IRQ acknowledgement; the leaf adds no broad acknowledgement or global
mask manipulation. Unknown callback/owner takeover is terminal, never repaired
by overwriting a foreign owner.

Clear mailbox capability **before** stop/pause/close/fault/native ownership
mutation and before allocator reassignment. Allocator exit observation plus the
composed guards handles same-tuple ABA. Ordinary gate-off may atomically replace
live authority with a valid captured tail; force-stop must not do so. A pending
old IRQ may run only the current mailbox and due-time checks; it cannot reuse an
old token. No synchronous waiting inside interrupted work, no nested BIOS
critical syscall and no IRQ enable from the callback. Preserve MIPS GPR/HI/LO,
GP/SP alignment and original interrupt state exactly.

## 6. Finite implementation sequence and stop conditions

1. **Local unconnected module:** implement pitch-only live/tail commits and
   one-slot absolute-edge scheduler. Test all24 voice positions, all dirty-bit
   combinations, foreign pending masks, normal Flush before/after, same-tuple
   steal, pending KON/KOFF, pause/cancel/fault and tail-to-new-note ABA. Compile
   MIPS-I; execute ABI/delay-slot tests. No timer enabled.
2. **Separate clock-only candidate, after activation scope is reconciled:** port
   the one-shot ownership/terminal envelope to the current common resident;
   exercise moving128-sample deadlines, phase changes and bounded own diagnostics
   without any SPU write. Require actual guest terminal-stop/no-late-callback
   evidence, which the historical heartbeat did not obtain. Include native
   sound/custom workload, not idle title alone. Record max handler lateness,
   clock-wrap ambiguity, target-programming lead failures, native busy gaps and
   missed edges. A missed edge or ownership anomaly ends the trial; do not
   silently relax the limit or turn on audio.
3. **One record14 pitch-only internal test, only after stage2 passes:** enable
   one guarded hardware pitch store per due edge; compare the affected phrase
   against source reference and the current60Hz control. Exercise release,
   stop/replay, pause/resume, ordinary native cue handback and representative
   SE/voice competition. Use built-in audio plus bounded own-status observations;
   no RAM export, savestate or repeated user auditions.
4. **Production promotion:** rerun common host/ABI/loader/lifecycle tests,
   full65 build/layout bounds and the targeted actual-game regression. Report
   measured edge jitter and remaining source-phase/codec differences. Do not
   label hardware/source equivalence from a passing model or non-silent WAV.

If stage2 shows the existing VBlank/native critical path can block more than
the declared edge budget, stop this candidate. Do not enable nested IRQs or
reorder native callbacks to force it through. That is the evidence-based point
to decide whether a fixed-rate waveform representation is preferable; no new
interrupt architecture is automatically authorized by a failed trial.

## Preservation and provenance

All new files are confined to `family-pack-work/lfo`. Published33,
checkpoint106 and existing heartbeat/native source were read only. The pinned
official files were already materialized privately by the RR0 worker under
`family-pack-work/rr0/private-official-source`; its
`official-source-provenance.json` records hashes/blob identities. Those external
source files are **not** part of this authored source-only set. This plan itself
performs no MMIO, media build, IRQ hookup, installation or external publication.
