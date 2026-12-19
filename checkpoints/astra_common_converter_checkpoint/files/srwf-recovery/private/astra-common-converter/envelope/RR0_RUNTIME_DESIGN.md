# RR0 one-shot: bounded native-mainline extension design

2026-10-29. **Read-only design review; no runtime, existing source, candidate media, or tests changed.** This memo is the only file added by this follow-on task. The existing envelope `MANIFEST.json` predates this memo and is not silently updated.

## Conclusion

A small, explicit **held one-shot tail mode** can use the established native KeyOn → source shadow override → ordinary Flush path. It must preserve a current live lease after musical gate-off, rather than reuse the existing `srt_token`, whose contract assumes KOff has already been queued and the live lease released.

Recommended marker: `RELEASE_HOLD_UNTIL_SAMPLE_END`, initially **only for the two examined record9 plateau-envelope one-shots**. At musical gate-off, transfer the event into a held-tail entry while retaining the same native lease and record; do not queue KOff or cancel pending KON. Native allocation and stealing remain unchanged and may still steal this voice. After a positively established same-note one-shot completion, retire the lease/record through the existing own-bit stop helper. Hard stop, pause, cancellation and faults use a separate force-stop path.

This is a feasible design boundary, **not proof that SPU terminal detection, bank-close timing, pause behavior or SE coexistence already works**. No 501Hz physical-idle admission, all-writer rollback, new allocator or voice reservation is proposed.

## 1. Source behavior and deliberately narrow scope

The two currently refused source regions are:

| Source registration / region / key | Source shape | Nominal waveform duration | Gate evidence |
|---|---|---:|---|
| 9 / 0 / 36 | PCM8, loop off,4415frames, unity48; AR31,D1=DL=D2=RR0,KRS0 | about0.2002s | shortest81ticks at447761us/quarter, PPQN480: about0.0756s |
| 9 / 9 / 60 | PCM8, loop off,3747frames, unity84; same envelope fields | about0.3399s | durations218–240ticks at the same tempo |

These nominal times explain why arbitrary finite RR is wrong: keyoff can precede waveform end. Original SCSP RR0 makes no release attenuation update; its current level is retained until waveform termination or reuse.

**RR0 is not generally equivalent to ignoring KOff.** If keyoff occurs during attack/D1/D2, source RR0 freezes the current level, while an un-keyed-off target may keep progressing. The initial marker must therefore require a proven plateau envelope at the relevant gate: current two cases have rapid AR31 followed by D1=DL=D2=0. The exact target plateau-before-gate condition remains part of the paired source/PS test, including dispatch quantization. Future RR0/ongoing-envelope regions stay refused; they are not covered by this design.

Converter metadata should carry, in a validated immutable side table aligned to final region IDs:

- release semantic enum, with the existing normal mode as zero/default;
- original region identity and source loop mode;
- source frame count and PCM format;
- converted one-shot ADPCM block count, padded terminal length and verified terminal flags;
- source envelope/plateau proof identity, not merely the value RR0;
- no generated wall-clock timeout presented as end-of-sample proof.

Sample frame count is useful for diagnostics and bounded watchdogs. Pitch/bend and resampling mean it is not an unconditional elapsed-time completion detector.

## 2. Existing exact integration points

| Current component | Observed behavior | Required bounded change |
|---|---|---|
| `driver/srwf_layer_native.c:sln_off` | Validates current note, then either `srt_stop_capture_locked` or `sov_stop_locked`; clears `native.valid[j]` on nonnegative result | Dispatch normal gate-off by release semantic. Hold mode moves event/id/wheel state into a distinct held-tail entry and retains current native token/valid flag. |
| `driver/srwf_release_tail.c:srt_stop_capture_locked` | Calls `sov_stop_locked`, then snapshots the released record/epoch | **Do not call it** for hold mode. It necessarily queues KOff. |
| `srt_owned_locked` | Requires inactive/unleased epoch state, invalid live shadow lease, state/tone/basepitch0, full54-byte snapshot equality and no pending KON | Existing released-tail type cannot represent an active hold; do not relax its guard globally. |
| `driver/srwf_native_voice.c:snv_apply`, `sov_apply_locked` | Current epoch plus live shadow lease guard; stale result does not authorize writes | Reuse this live authority for held-tail gain/pitch refresh. ADSR must remain unchanged. A narrowly named gain/pitch-only helper is preferable to routing held tails through released-tail guard. |
| `srwf_native_alloc_observe` / `svl_observe(SVL_ASSIGN)` | New original allocation advances epoch and invalidates old ownership | Reuse unchanged for native BGM/SE/noise stealing and same-tuple ABA. Never reserve held voices or alter priority. |
| `sln_cancel` | Calls `sln_off` for live entries, then merely clears released-tail valid flags | Add force-stop handling for held entries. Clearing held metadata alone would leave hardware playing. |
| `timer-layer-runtime-adapter/layer_runtime.c:lpr_pause` | Calls `sln_off` on transition to pause; comment explicitly says retire held voices, do not recreate on resume | Split ordinary gate-off from force-off. Pause must not accidentally enter hold mode, and must also address already-held tails. |
| `layer_player.c:lp_stop` | Unbind → strict stop/cancel → validate no notes/tails/native valid → close → release bank pin | Include held entries and pending terminal/force-stop reconciliation. A queued KOff is not proof a bank can be immediately reused. |
| `layer_strict.c:cancel` | Counts remaining `notes[].live` and unresolved latch | Count held live leases too; do not report canceled while a held token remains. |

`slp_native_bind` currently enables state-aware values but does not call `sln_tail_mode`. The new semantic must not be implemented by switching on all existing release tails globally.

## 3. Held-tail state and lease rules

Suggested bounded state machine, at most24 entries indexed by native voice:

```
LIVE_NOTE
  musical gate + normal mode -> existing ordinary stop/released tail behavior
  musical gate + validated plateau RR0 one-shot -> HELD_ONESHOT
HELD_ONESHOT
  source CC7/11, pan, bend, CC1, master/fade -> guarded gain/pitch refresh only
  original allocation reuses voice -> STALE; forget old token, write nothing
  positively established same-note one-shot end -> owned ordinary retirement
  hard stop / pause / cancel -> owned force-stop, not musical gate hold
```

A held entry stores the existing full live `svl_token`, note ID, generation, event and wheel state, plus a small onset/terminal observation state. Keep `native.valid[voice]`, epoch `active/leased/note`, shadow lease, and native state1 unchanged until genuine retirement/reuse. Musical gate tracking can clear `notes[i].live` once its data has moved atomically; this must not clear the backing live authority.

The original allocator remains the only allocator; no priorities, candidate masks, SE ownership, reserved voice count, or stealing branch is changed. Keeping sound alive longer naturally changes hardware ENVX and may affect native choices. **Do not claim byte-identical allocation outcomes or guaranteed preservation of every SE tail.** An original steal is permitted and invalidates the old token before further custom writes.

Retaining native state1 until the next bounded terminal poll is a small semantic lifetime change, not an allocator replacement. Test its end-to-next-allocation window: the audited free branch requires state0 **and** cachedENVX0. If terminal polling is too late, state1 can affect the original free-versus-priority branch. Do not hide this by clearing native cache/priority/age or adding a new “free-only” allocator.

Alternative considered but not selected: perform normal logical release/record clearing without KOff, then use a released-tail snapshot. That would require a new split stop primitive, special pending-KON handling, and a guard that survives legitimate cachedENVX/age writes. The existing `srt_token` full-record snapshot deliberately becomes stale on those writes and cannot provide reliable later force-stop authority. Reopening that whole guard is larger than retaining the already-proven live lease.

## 4. Onset, sample-end, and forced stop

### Pending-on is not completed playback

A source gate can close before the next ordinary Flush. Hold mode must preserve its own pending KON and original dirty setup; it must not copy `sov_stop_locked`'s KON suppression. An initial ENVX0 or stale ENDX1 can belong to pre-KeyOn hardware state, so neither alone may retire the new token.

A bounded proposal is to require a confirmed same-note onset/ordinary-Flush boundary before terminal observations are armed. For these finite one-shots, a seen-positive-ENVX state followed by terminal ENVX0 is a candidate witness; ENDX with verified clear/set semantics can strengthen it. Exact observation ordering, attacks not yet positive, sample completion between polls, and stale ENDX from the previous note must be tested against the actual PS core before selecting the witness. Keep the normal Flush; do not add an extra global Flush or raw KON writes.

All checks and retirement occur in the existing CPU critical section shared with the original allocator. Revalidate generation, epoch and live shadow identity immediately before any record/mask write. If reuse occurred, drop only the old local entry; never clear a `native.valid` slot now containing a different note. Delayed callbacks after stop/rebind perform no writes.

The converter's current `encode_oneshot` terminal block flag1 is supported by the existing v004 one-shot repair and software decode regression. Those prove the flag/payload contract and bounded earlier game improvement, **not exact ENDX/ENVX transition timing for this new mode**. Polling and recovery require a specific terminal test, not an assumption that PCM silence equals lease freedom.

### Global stop, pause, fade and bank lifetime

- Ordinary gate ignores KOff only in the validated hold mode. Hard stop/pause/cancel does not.
- Master/fade updates must include held entries so a title/battle fade does not leave a plateau tail at full volume.
- A force-stop must use current-token own-bit operations and preserve every foreign mask/record. If hardware has already ended, redundant own KOff plus normal record/lease retirement is acceptable only under the same ownership guard.
- Choose any emergency target release fields explicitly for hard-stop behavior, not as a claim that source RR0 mapped to a finite RR. No fields are selected by this memo. Queued KOff alone is not immediate physical silence.
- Keep sample memory pinned through terminal completion, verified reassignment, or the existing explicit stop/close reconciliation. An uncertain token/unknown effect cannot be made safe by clearing a fault or held flag. This follows the existing unresolved latch rather than introducing global rollback.
- `lpr_stop` unbinds dispatch before close, so a pending force-stop completion cannot rely on continued normal player ticks without an explicit bounded close/drain callback. Inspect the existing `lp_ops.close` implementation before selecting that handoff; this read-only pass does not establish its physical-tail guarantees.

## 5. Why PS RR31 is not an established exact-hold substitute here

The local validated target fitter supports shifts0..26 and refuses slow release shifts outside that subset. `timer-generic-audio/ps_envelope_model.py` has one explicit constant-hold exception: **decreasing, nonexponential sustain, shift31, stepcode3**. Its release path always supplies stepcode0. This sustain exception is not evidence for RR31 hold.

The older `ss_envelope_plan` likewise describes special slow-counter behavior as outside its validated domain. No local original-SPU execution test found in this pass establishes RR31 as an exact release hold. Therefore this design does **not** replace RR0 with RR31 or assert that RR31 is infinite. If that alternative is investigated later, require a pinned PS-core/hardware-backed test of both release modes and counter behavior, not extrapolation from the host diagnostic model.

## 6. Minimum tests before any integration

1. **Legacy parity:** normal release mode still follows existing calls/records/masks. Current9 profile outputs and unrelated driver paths unchanged.
2. **Gate hold:** actual native single-tone KeyOn followed by hold gate produces no own KOff, preserves pending KON before Flush, retains live token, and moves exactly one note into held state. Duplicate gate-off is idempotent.
3. **Control refresh:** held pan/volume/expression/bend/CC1/master/fade updates only its current gain/pitch; no ADSR/MMIO/start/EON/noise rewrite. Fresh ADSR setup still happens once before onset.
4. **Steal/ABA:** all24 voice positions, ordinary SE/noise and same-tuple reallocation; stale refresh, terminal poll, force-stop and delayed gate callbacks change no foreign state or masks. Do not clear a new note's `native.valid`.
5. **End timing:** native PS-core or standard-emulator trace for current record9 ADPCM endflag1, including keyoff-before-end, gate-after-end, end before first poll, early ENVX0, stale ENDX1, pending KON, maximum exercised pitch/bend, and onset/setup latency. Source/PS waveform comparison must show preserved post-gate sample audio.
6. **Force paths:** pause/resume, explicit stop, fade-to-stop, song switch, fault cancellation, epoch/session change and engine reset. Global stop never just forgets a sounding held entry. Rebind and VAB close stay blocked until their actual existing close contract is satisfied.
7. **Native choice boundary:** hardware end→poll→next original allocation ordering; compare native allocation behavior under BGM+SE load without changing its algorithm or priorities. No claim of unchanged voice pressure from host-only arithmetic.
8. **Marker rejection:** looping sample, invalid/missing terminal metadata, RR0 with progressing envelope at gate, unknown source pitch path or incompatible semantic flags refuse instead of defaulting.

Use stage-copy host/ISA tests first and only existing approved compiler/core. Then one grouped in-game comparison can cover the two actual RR0 regions; do not request two separate user listening exercises merely to compensate for missing automated evidence.

## 7. Read-only evidence and source-only deliverables

The primary code anchors read in this pass, with SHA256:

| Path | SHA256 |
|---|---|
| `srwf-code-recovery/driver/srwf_layer_native.c` | `40fc1dd1b0751058a46d371a5b8361c093cbbe93c0ea740e4a14bb056019739f` |
| `srwf-code-recovery/driver/srwf_release_tail.c` | `88951b9cbca553f262f5fbe162747e3a87ad2f116e675a617dcd6aa5979b2efc` |
| `srwf-code-recovery/driver/srwf_owned_voice.c` | `1a660140eab777e84a4e13b11f0d67e6b5357ce1b3d30f5c73313c85ce83ef8e` |
| `srwf-code-recovery/driver/srwf_native_voice.c` | `213493598473af994329eb98d54c41658fdf52bc7c3f819d5d42d83e0ace6f3b` |
| `srwf-code-recovery/driver/srwf_voice_shadow.c` | `5ae86b7c7bac8cf977d8c483a3cd202a939f967fd35133e2a93bd8abe67db574` |
| `srwf-recovery/private/timer-layer-runtime-adapter/layer_runtime.c` | `748681134ad24241edcf98d59c6da2f13638ef7dac42c8a86c89b7b7ac492469` |
| `srwf-recovery/private/timer-layer-player-workspace/layer_player.c` | `26f2c0dbc0000796a397a96c5cf5d79d373d738dcb1ff51f63641dbe752055bf` |
| `srwf-recovery/private/timer-layer-strict-policy/layer_strict.c` | `b4e8edc004c80f2e3a50fa307804d0eab2aebacec0f9c077844267cebb891b73` |

Additional existing evidence: `docs/PS1_RELEASE_TAIL.md`, `docs/PS1_VOICE_TRANSACTION.md`, `timer-newnote-idle-consumers/{README.md,FIELD_CONSUMERS.md}`, `driver/test_release_tail.c`, `driver/test_layer_native.c`, and `tools/{retire_oneshot_tails.py,test_retire_oneshot_tails.py}`. The older physical-idle audit is cited only for exact retained-field/allocator facts, not reopened as a required implementation route.

The stage source-only set is six files: `common_envelope.py`, `test_common_envelope.py`, `gate_phase_proof.py`, `test_gate_phase_proof.py`, `README.md`, and this `RR0_RUNTIME_DESIGN.md`. Private per-key JSON reports, logs, caches and any generated oracle binaries are not part of that source-only set. The parent receives current file hashes separately; publication remains separately scoped. No new runtime test was executed by this memo-only follow-on.
