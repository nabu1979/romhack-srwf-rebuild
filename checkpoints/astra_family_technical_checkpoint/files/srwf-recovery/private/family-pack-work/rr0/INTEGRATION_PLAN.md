# RR0 natural completion: concrete next integration, not adopted

## Result and selected clock

`rr0_natural.c/.h` is an **unconnected decision model**, not a runtime certificate.
508,752 C/Python timer1 interval cases,131,072 timer2 phase/wrap/zero-reset cases,
170 lifecycle groups and48 timer2 natural-gate cases pass. Both use actual
COUNT observations, never nominal60Hz or `lpr_clock_tick()+735`.

Prefer the **same planned exclusive timer2 divide-by8 lease** as fast-LFO work.
No separate timer owner or GPU-write observer is proposed. Read COUNT only,
never MODE. For two same-lease synchronized raw low16 reads, credit
`max(current - previous - 1, 0) / 96` (integer floor). Decreases earn0; do NOT
modulo-unwrap. Even missed full wraps only undercount. Zero resets also cannot
increase this bound. Thus RR0 does **not** need the fast-LFO scheduler's maximum
observation-gap/phase guarantee. It still needs lease ownership, pinned core,
CPU100%, no synchronization/target reset, and invalidation on any arbitrary
COUNT/MODE change. Moving TARGET alone does not reset COUNT.

The old timer1 helper remains available only conditionally. Its domain requires
observation of every timing-affecting GPU write; equal endpoint GPUSTAT values
are not enough. Until an observer exists it is unqualified. Do not build that
observer solely for this RR0 change.

Pinned source evidence is private `private-official-source/timers.cpp`:
`AddSysClkTicks`, `UpdateForRead`, `GetReadCounter`, `ReadRegister` establish
synchronized timer2 /8 counts and no GPU dependency; `spu.cpp` establishes
768masterticks/sample, every-other-sample KON/KOFF application, four-sample KON
delay and ENDX clear. Eight conservatively elapsed samples after exact Flush
are a warmup guard, not an audio fidelity threshold. Source hashes are in
`official-source-provenance.json`.

## Concrete source diff targets

1. **New versioned converter candidate**, outside frozen sources:
   fork `astra-common-converter/common-batch-v4/record9.py` plus RR0 bundle API.
   Preserve original RR0 sample/certification/force-policy checks, but introduce
   an explicit capability `owned-natural-completion-v1`. Keep ORIGINAL source
   note durations, not the P735/H1470 cluster extension, in this candidate.
   Descriptor carries eligible region/sample certificate identities. Never
   relabel or mutate the old conditional bundle. Admission refuses absent
   capability. No claim that arbitrary RR0, looping, noise or modulated regions
   are supported; eligibility remains source and encoded-byte checked.

2. **`src/srwf_layer_native.h/.c`**: add bounded24-entry RR0 gate state keyed by
   existing full SVL token plus bank generation/sample certificate. Begin only
   after successful allocated-note commit, keeping `notes[].live`, native valid
   token, calculated/LFO identity and selected-bank pin. `sln_off` becomes a
   musical gate request for eligible RR0: no immediate `srt_stop_capture_locked`,
   no `retire`, no clearing native valid/live until completion. Other regions
   retain exactly the current path. A same-key retrigger has a distinct note and
   epoch; it cannot release an earlier/later held note by matching key alone.

3. **Shared post-normal-Flush wrapper** at original callsite`0x800FA9BC`, the same
   one proposed by LFO work. Authenticate preimage/caller ABI and preserve all
   outputs. Call original Flush exactly once, then while native exclusion still
   holds identify QUEUED tokens whose exact own KON was consumed in that call.
   Current zero pending bits alone are insufficient. Capture a fresh timer2
   COUNT snapshot after that call and associate its lease epoch/unique Flush
   witness with the onset. No new global Flush and no extra musical tick.

4. **Native callback servicing** before `lp2_callback` score work: under the same
   native exclusion, recheck both `svl_owned`/`svs_owned`, sample-bank identity,
   no own pending KON/KOFF, then fresh COUNT followed by synchronized read-only
   SPU ENDX. Credit only same qualified lease epochs. After a musical gate request
   and>=8 conservatively elapsed samples, own ENDX1 authorizes the existing owned
   release path. `srt_stop_capture_locked` (or owned Stop if no tail mode) remains
   the sole native writer; acknowledge its actual result. Failure keeps FAILED
   state and bank pinned; stale/reallocated token retires only local state and
   never writes the new owner. Do not infer silence from native state0 or mixed
   audio. Read only the bounded owned ENDX/status needed, not raw live RAM export.

5. **Explicit force/effective release separation**:
   add `sln_force_off` and route `sln_cancel`, `common_runtime.c:lpr_pause`, Stop,
   Close, fail-stop and recovery through it. Existing `sln_cancel` currently calls
   `sln_off`; leaving that unchanged would incorrectly defer cancellation forever.
   Force does not require ENDX/warmup but still requires current ownership and
   the explicit fastest-linear forced-stop candidate policy. Preserve existing
   error/unresolved semantics and do not unpin on failed Stop/Close. Emit a
   distinct effective native-release observation only after successful native
   release, not when the source clock merely removes a gate ID. This event is
   the anchor needed to test held-state cleanup and post-Flush KOFF consumption.

6. **Bank/start/stop paths** in `common_player_v2.c`, `common_runtime.c` and
   `immutable-bank-runtime/layer_player.c`: held RR0 is a live native owner,
   so no unload/rebind/Close success while any held/failed ownership remains.
   No extra reserved voice and no independent IRQ. Fail admission when the
   shared timer2 lease is unavailable; do not silently fall back to735 arithmetic.
   Native allocator reuse remains authoritative and is checked by full epoch.

## Finite integration tests / adoption gate

- Link new adapter to the authenticated original native KeyOn/allocator/Stop/
  Flush instruction harness. Verify queued KON→exact ordinary Flush→warmup→
  observed ENDX→gate request→owned Stop→next ordinary Flush, including gate
  before Flush, natural end before gate, same-key overlaps and allocator steals.
- Enumerate all24 voices, stale generation/epoch/bank/certificate, pending own
  triggers, clock lease invalidation, multiple wraps/zero resets, callback
  delays, native failed Stop/Close, pause/resume, cancel-before-Flush and repeat
  Stop. Assert exact allowed writes, foreign state unchanged, no duplicate
  KON/KOFF, and no bank unpin while held/failed. Combine with LFO publication so
  the single post-Flush observer has one provenance/locking contract.
- Replay record9 ORIGINAL-duration first/steady streams, compare onset order
  against original plans, and bound concurrent retained voices under actual
  ENDX scenarios. Do not reuse old extended-gate full65 equivalence as evidence
  for this different policy.
- Only after lease +wrapper +effective-release integration tests, build one
  new internal pack and collect bounded own counters for starts, post-Flush
  witnesses, waited samples, ENDX completions, force releases, stale retirements
  and errors. No raw RAM dump/savestate. Compare record9 RR0 onset windows and
  stop/replay; absence of clipping alone is not end-to-end timing proof.

The immediate integration blocker is **shared timer2 lease/post-Flush producer**,
not further arithmetic helpers. Current production remains the explicit old
conditional RR0 bundle. This document is a diff plan, not permission to activate
new IRQs or publish artifacts; root owns that decision and GUI ownership.
