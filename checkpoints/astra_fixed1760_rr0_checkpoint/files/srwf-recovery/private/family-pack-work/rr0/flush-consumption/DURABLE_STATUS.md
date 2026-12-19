# RR0 exact ordinary Flush consumption + lifecycle candidate

2026-10-30 UTC. **PASS_SCOPED_LOCAL_ADAPTER; UNCONNECTED; NOT_ADOPTED.**
Only this NEW directory was authored. No frozen/production/repository source,
media, GUI, installed emulator, ROM/BIOS input or external state was changed.

## Concrete result

The old missing producer is now a concrete bounded candidate, not an assertion
that native pending RAM became zero. Native direct Flush emits both KON halves
unconditionally; a later same-half write can replace pending bits in pinned
DuckStation. Waiting eight samples after an assumed emit cannot repair a lost
onset. Conversely, one synthetic minimal ordinary Flush takes1602 instructions;
this suggests successive ordinary calls already consume earlier onset, but is
NOT an exhaustive reachable-path/cycle proof. We do not depend on it.

The candidate observes the **final** native emitted masks at two exact internal
JALs, while an outer wrapper holds existing native exclusion:

- Ordinary callsite `0x800FA9BC` delegates original Flush `0x800FDCC8` once.
- KOFF helper callsite `0x800FE088`; KON helper callsite `0x800FE0A8`.
  Both delegate original helper `0x800FE478` once, with exact final a0/a1 and
  preserved caller delay-slot OR. Auto callbacks before these calls cannot make
  a guessed pre-Flush snapshot look like actual emission.
- At the inner tap, qualify direct mode (`0x8012D0A8 & 1 == 0`) and SPU base
  (`*(u32*)0x8012CFDC == 0x1F801C00`). Deferred/aliased writes produce no witness.
- After original Flush returns, read ENDX to synchronize pending SPU samples,
  then read pending KON. Pinned KON reads return pending bits but do not sync.
  An exactly emitted current-owned bit now zero was consumed, because no later
  same-half writer exists inside the authenticated exclusion window. This works
  when the first observed value is already zero; a preceding1 is unnecessary.
- Polling has a **shared total4096 iteration budget per wrapped Flush**, across
  all24 voices and KON/KOFF work. Each iteration does at most six16-bit reads.
  This bounds the candidate's own loop; callback WCET and wall-clock/audio
  acceptance are NOT certified. Timeout retains failed owner/bank. No extra
  Flush, musical tick, MODE read, timer write, IRQ or timer lease is added.

`native-path/NATIVE_PATH.md` gives exact original/pinned source evidence and
qualifications. Full original SHA256 remains
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`;
pinned DuckStation revision is `dd4a0eb77`, CPU100%, standard8MiB test domain.
No claim is made for arbitrary cheats, host mutation or PS hardware semantics.

## Actual native adapter and three separate events

`rr0_native_adapter.c/.h` sidecars the existing `sln_adapter`, actual
`svl`+`svs` ownership, and actual `sln_off` -> `srt_stop_capture_locked` ->
`sov_stop_locked` implementation. It does not replace those writers with a
pure model. The copied `rr0_natural.c/.h` is byte-identical to source3 CPU-max
candidate; source1/2 semantics are not altered.

1. **Musical gate**: `rra_gate` requests the RR0 gate but retains `notes[].live`,
   native valid full token, calculated state and selected bank. Exact sample/
   pitch/nonnoise/nonrepeat immutable certificate is still caller-validated.
   This candidate additionally admits only exact record9 shadow envelopes
   ADSR1=`0x0CFF`, ADSR2=`0x5FC0`, explicit fastest-linear-shift0 force policy.
2. **Actual native release queued**: after exact KON consumption, >=8 qualified
   CPU-max samples and current own ENDX1, service invokes the actual own-bit Stop.
   `releases`/`forces` increment only after successful actual release and token
   acknowledgement, never merely because a score gate ID disappears. Failed
   Stop keeps FAILED, native ownership, local live note and bank. Stale tokens
   produce no foreign writes and conservatively latch an unknown bank lifetime.
3. **Force quiescence / bank-safe candidate**: cancel, pause, Stop and Close use
   explicit force, never musical RR0 off. Force returns boundedly even if COUNT
   never moves. But native Stop/Close only queue KOFF; neither return is proof
   hardware stopped reading the bank. Capture the actual post-Stop `srt_token`.
   A subsequent ordinary Flush must emit its own KOFF and no own KON; exclusion-
   held pending KOFF/KON0 then proves consumption. Start a NEW conservative
   release clock after that observation. Only >=8 samples + synchronized ENVX0,
   unchanged captured release token, no own pending triggers and IRQ9-disabled
   SPUCNT permit clearing that force hazard. Close remains pending without
   calling native Close while any force/unknown hazard remains. Native checked
   Stop/Close failure retains pin and context. Whole Close transaction is under
   the same exclusion, including pre/post pointer/mode/IRQ checks.

Why eight after KOFF: during four-sample KON delay ENVX0 can coexist with a
future ADPCM fetch; KOFF does not clear the delay, and simultaneous KOFF then KON
lets KON win. Exact supported envelope plus eight conservatively elapsed samples
covers delay and first release tick; ENVX0 then implies Off. IRQ9 must be disabled
because pinned Off voices can otherwise continue ADPCM fetches. Configuration/
run continuity is an explicit obligation, not inferred from two equal snapshots.

A stopped/unqualified COUNT can leave Close pending indefinitely, but no single
force/Stop/Close call spins on it. Retain the bank; do not override with ENDX,
nominal60Hz, wall-clock, or a native void return. Non-RR0/untracked force, failed
postcommit admission and lost ownership latch an unresolved lifetime hold; there
is no unsafe local reset shortcut. The old static resident retains native VAB
storage anyway; this sidecar does not authorize sample free/upload.

## Concrete integration route, not activated here

1. Bind a fresh sidecar while idle and bank already pinned. After successful
   `sln_on`, under the same native exclusion call `rra_track_locked` only for
   separately certified eligible regions; retain failures, never relabel the
   old conditional converter. A new converter capability/original-duration
   descriptor remains necessary.
2. Use the THREE authenticated scalar hooks with `rr0_native_wrappers.S` and
   `rr0_native_wrappers.c`. These are two generic ABI wrapper functions over
   three callsites. Preserve all preimage/delay words and original outputs.
3. Route musical RR0 off to `rra_gate`. Service `rra_service` at native callback
   tail BEFORE score work AND before bound/paused/stopped early-outs, so held
   release hazards can progress even after musical cancellation.
4. Route cancel/pause/fail-stop/recovery through explicit `rra_force_off`/
   `rra_pause`/`rra_cancel`; owner Stop through `rra_stop`; Close through
   `rra_close`. Return1 means pending retained bank, not success. Never call the
   old unconditional Close/clear-owner path after a failure/pending result.
5. Original Close is void and does NOT null the owner context pointer. A checked
   callback must verify its actual context reset / owner-active postconditions;
   pointer-null would falsely fail. Native Close is not a silence certificate.
6. Keep sidecar/sample/certificate/callback backing alive until reconciled.
   `rra_wrapper_bind(NULL)` refuses while its active sidecar is pinned.

## Verification against final source

- **937 host cases pass**, linking actual existing native ownership, shadow,
  Stop, release-tail and layer C, not a replacement Stop model. All24 voices,
  original gate ordering, same-key overlap, stale/bank identities, emission/
  mode/pointer/4096timeout refusals, stationary counter, failure/retry, nested
  Flush exclusion, exact envelope admission, IRQ9/ENVX/clock changes, all24
  simultaneous natural/forced hazards, unknown lifetimes and Close mutations.
- The same937 pass ASan+UBSan. LeakSanitizer is not run: executor ptrace
  incompatibility; fixture/adapter allocate no heap.
- **9 native-path groups pass**: exact original Flush all24 KON/KOFF emissions,
  filtering/callback mutation, direct-mode guards; explicit pinned-semantics
  oracle36,864 voice/phase witnesses and36,840 same-half overwrite adversaries.
  The competing writer adversary is NOT asserted reachable in original F.
- **60 authenticated native Close instruction executions pass**, confirming
  pointer retained, context reset, own KOFF queued and zero SPU stores in
  synthetic distinct-VAB fixtures (complex volume helper intentionally skipped).
- **50 independent MIPS-I wrapper cases pass**: all24 voices x SPmod8=0/4 plus
  two patched original ordinary-tick cases; exact original RAM/MMIO/args/output
  equality,192 actual C callback caller/GP/v0/v1 clobber checks, zero load
  hazards. Wrapper uses caller scratch, never kernel-reserved k0/k1.
- Full opt-in adapter links with actual native C under pinned MIPS-I toolchain:
  29,124text bytes,8data,32bss; no undefined symbols; opcode checks pass. This
  closure is not a final all65 resident implementation/execution/WCET proof.
- Final bounded independent lifecycle review found no additional concrete
  safety blocker. Review is scoped, not runtime/audio/production approval.

Reproduce from workspace root:

```sh
D=srwf-recovery/private/family-pack-work/rr0/flush-consumption
python "$D/host-tests/run.py"
python "$D/host-tests/run.py" --sanitize
python "$D/native-path/test_native_flush.py"
python "$D/native-path/test_wrappers.py"
python "$D/lifetime-review/test_native_close.py"
# fresh output directory required
python "$D/build_adapter.py" --out "$D/mips-link-recheck"
```

## Remaining exact gates

No denial or access block occurred. This resolves the exact local emission/
consumption producer and supplies a bounded actual-native lifecycle candidate.
It does NOT certify the remaining source3 software-writer/configuration/run
qualification, final all65 resident bridge/callback/Close routing, original-
duration converter capability/held-voice bound, real polling cost, runtime own
counter evidence, sample memory lifetime reconciliation under arbitrary steals,
or audio/full-song acceptance. Those need a new isolated integration candidate,
not mutation of frozen sources or a general timer/IRQ subsystem. No GUI trial,
ROM/BIOS upload/export, install, savestate, publication or production adoption was
performed or authorized by these local results.

Checkpoint only authored source/analysis and hash/counter reports listed by
`SOURCE_ONLY_MANIFEST.json`. Exclude objects/ELFs/test executables/caches/logs,
original inputs and vendored source. A source inventory is not save/push approval.
