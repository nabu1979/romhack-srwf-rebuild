# Independent bounded next-step review: actual-workload timing

2026-10-30 01:57 UTC. Read-only source/runtime-evidence review; no GUI,
installation, media preparation, executable changes, or external writes.

## Decision

**Choose A: one separately isolated, finite RAM-only successor. Conditional GO
to implement/review it, not a current runtime GO.** Count an entry/scout-endpoint
delay of at least `0x3000` as a quality-invalid late event instead of terminating
on that criterion alone. Keep the 65,536-service budget and every other existing
hard stop, including **ANY witnessed overflow**. Do not add pitch/SPU work,
absolute scheduling, reacquisition, or restoration of unknown hardware state.

A changes the existing callback and owned diagnostics only. B would change the
acquisition point and require a newly authenticated MAIN-context hook plus its
transparent displaced-instruction envelope, MAIN/SR/critical-entry proof, and
native-registrar ABI/GP preservation. Current scout artifacts explicitly do not
provide an authenticated polling hook. SoundSelect static render/handler mapping
is not itself that proof. B is therefore not the lowest-intrusion successor and
must not be silently added if A has an unhelpful result.

The late criterion was an explicitly optional feasibility rejection cutoff in
the prior review, not the safety basis for a no-SPU callback. It may be retained
as a sticky invalid-quality count while the independently checked no-wrap
one-shot remains observable. This is not relaxing a musical acceptance limit:
96 ticks remains a statistic, and the user did not require one-sample latency.

## Concrete attribution gate

Current baseline identity is `build-01/build.json` SHA256
`89e947953e48a46c9509f6b42700b8e21f5dcde2a3f12fc9cb50a048cf9c5dcc`.
Its symbol `status=0x80256d70` is the current `lpr_diagnostics`, not an address
copied from historical compact builds. `common_runtime.h` defines seven u32
fields followed by initialized/bound/busy/fault bytes; record is +20, quality
is +24, and those four bytes are +28..31. Current session/custom_active/trial_fault
symbols are `0x80259efc` / `0x80259ef8` / `0x80259ef4`. Derive and authenticate
these from the exact current build and source/layout when implementing.

The source deliberately unmasks IRQs around `lpr_start`'s immutable validation.
Thus busy1/unbound is a real loading/transition state, not a stable music sample.
IRQ exclusion freezes the CPU writers while the callback reads their scalars;
no baseline seqlock or other baseline write is needed. Read a bounded coherent
snapshot and classify uncertain, unexpected or busy state as noncustom/transition.
An eligible record14 snapshot requires exactly initialized1/bound1/busy0/fault0,
record14 and a valid matching session; custom_active1/trial_fault0 provide a
useful explicit cross-check. Quality15 is a workload identity diagnostic, not
fast-LFO support approval.

**Entry-time bound14 alone is insufficient to attribute the preceding delay to
music.** Its due event could have arisen in loading. Store only the previous
rearm's workload identity/session in own RAM; the first callback after identity
change is TRANSITION. Admit a stable-bound14 interval only with matching eligible
snapshots at prior rearm and current entry, with stable current endpoint status
if separately sampled. A mismatch is ambiguous/transition, never rounded into
custom. Retain first/last source_steps (and/or bounded progress count) plus normal
UI playback observations: bound status can persist while paused and does not by
itself prove score progress. Describe the result as the observed bound14 subset,
not proof of which exact native instruction caused each delay.

Small own counters/maxima suffice: all valid entry/endpoint observations,
stable-bound14 counts and their entry/endpoint maxima and late counts, and
noncustom/busy/transition counts. Histograms need not be duplicated for every
bucket. Do not grow a tracing framework or collect music/raw RAM arrays.

## Finite implementation/test gates

1. Retain authenticated native preimages/current table/function provenance,
   exact INIT-halfword==1, one acquisition, callback/mask preservation, full
   GPR/HI/LO/GP/SP/SR transparency and the no-BIOS/native/SPU IRQ allowlist.
2. Test delay `TARGET-1`, `TARGET`, `TARGET+1`, and near the last no-wrap count:
   late observations increment the right own counter, remain active, and rearm
   using unchanged owned halt/read-flags/start ordering. Late+budget stops at
   exactly 65,536; late+overflow stops for overflow and never interprets a wrap.
3. Re-run overflow injection at every MODE/COUNT bracket and through the final
   halt, owner/config loss at each existing point, early/missing-target entry,
   native guard/redundant-init paths, inert callback, deferred MAIN cleanup,
   foreign-state preservation and no reacquisition. No late-count continuation
   may bypass any of these checks.
4. Current v3 checks MODE, target-reached flag and COUNT>=TARGET, but **does not
   reread the TARGET register after setup**. Do not call that explicit runtime
   TARGET-register authentication. If the successor claims such a gate, add and
   test owned read-equality (including changed TARGET before entry/endpoint and
   first-mismatch exit) and re-review the changed code; otherwise retain the
   documented unguarded-direct-writer limitation.
5. Test workload classification with each flag individually wrong, record and
   session changes, busy loading, a first bound14 callback, source progress,
   and a switch at each snapshot boundary. Unknown/mismatched observations
   never enter stable-bound14 counts. Every recorded entry/endpoint has exactly
   one classification; define denominators explicitly if a hard fault occurs
   between entry and endpoint.
6. Regenerate source/code/composition/media identities after tests. Re-run the
   exact dry loader, collision/capacity/load-delay/direct-target checks; preserve
   the bound baseline prefix. Existing v3 passing reports do not approve the
   changed bytes. Independent final source review precedes root runtime GO.

## One actual trial and the evidence it must close

One cold boot, pinned standard emulator 8 MiB/CPU100%, native startup and normal
No17 -> record14 route. No debugger hardware-register reads. Observe only own
bounded diagnostics and the existing baseline own status. Continue to the
65,536-service terminal budget unless an unchanged hard stop happens first;
the nominal ~190 seconds excludes service/rearm drift. Keep this a single
experiment, not a sequence of threshold or arming variants.

Required evidence: exact identities/settings, active/fault/services snapshot,
at least one active stable-bound14 subset with progressing source_steps, its
nonzero sample denominators/maxima/late counts, all terminal aggregates and
reason, and service stability over further ordinary guest progress. If an
early hard stop leaves no such subset, report that negative/unknown outcome
without asserting custom-workload rejection or automatically starting B.

Copy displayed scalars exactly and retain an unambiguous bounded screenshot for
uncertain glyphs. Entry/endpoint histogram sums equal their recorded-observation
denominators; they need not both equal services if a hard fault interrupts the
callback. Never correct transcription by forcing a sum. Record retained inert
callback as such unless actual eligible cleanup is observed. Close without a
state save, cold-boot the unchanged baseline, verify native/custom progress,
then close cleanly.

V3's prior baseline return is already closed: GUI_STATUS records unchanged
baseline coldboot01:48:25, record14 quality15/init1/bound1/fault0, progressing
ticks/source_steps, no-state close01:51:55 and no remaining DuckStation windows.
V3's fault8 at37,474 services still has unknown crossing relative to binding;
the uncertain histograms remain uncertain.

This scout can reject its measured latency criterion. Even a clean stable-bound14
subset cannot qualify service-relative cadence as fixed128-sample source edges,
172-Hz LFO phase, prospective real pitch-store latency, WCET, production timer
ownership, audio equivalence, or full-F music completion. Keep those separate
from this one bounded missing workload observation.

Reviewed current v3 source SHA256:
`f8a30f4ab936d3c697fc14ad584e8513d6bbc257c2d0cb59813a790e7fa06c06`.
