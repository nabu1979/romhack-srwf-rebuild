# Experimental layer/native integration boundary

Verified 2026-10-28. This is new isolated code, **not enabled in production**.
`srwf_layer_clock` issues source-order callbacks to `srwf_layer_native`, which
uses existing `snv`/`sov`/`svs`/`svl` native allocation and ownership guards.
No direct foreign voice manipulation, fixed voice reservation, new audio/media,
Colab change or quality decision is introduced.

## Inputs and fail-safe behavior

- The caller supplies a validated region table mapping source program/sample,
  key range and channel to the staged native VAB program. One native call must
  select exactly one normal tone. Missing mappings reject without allocation.
- Volume/pitch/ADSR computation is an explicit verified callback. There are no
  guessed per-region envelopes or fallback pitches. The explicit dynamic profile bridge is described in LAYER_PROFILE.md;
  accepted Mio arithmetic is reusable, but unapproved envelope/LFO policies for
  other regions are not filled by fallback.
- Generations and increasing IDs guard callback lifetime. Cancellation closes
  the binding once all tracked voices retire; delayed same-generation callbacks
  cannot reopen it. A failed stop keeps native/local tracking, sets fault and
  blocks rebinding. A later explicit cancel can retry the owned stop.
- Before applying controls, current composed native ownership is rechecked.
  Same-tuple reuse is detected by epoch. Native exhaustion is a counted drop,
  not foreign rollback. Unknown allocation side effects fail closed.
- Release-tail updates are **off by default**. Opt-in requires the bounded
  coverage/serialization conditions in [PS1_RELEASE_TAIL.md](PS1_RELEASE_TAIL.md).
  A valid released token permits shadow volume/pitch only, never ADSR writes.
  Full native-record matching can conservatively discard otherwise valid tails.
  Tokens do not prove envelope completion and cannot free sample memory.
- Clock cancellation is not a guarantee that a failed backend stop succeeded.
  Callers must inspect adapter fault/live state before rebinding or unloading.

## Verification beyond host-only fixtures

Host C integration tests connect actual v2 decoder, paired source clock, adapter
and existing guarded native layer. They cover region/lane mapping, separate
layers sharing PCM, control refresh, drops, foreign same-tuple ABA, generation
closure, opt-in tails without ADSR changes, and stop-failure tracking retention.
AddressSanitizer and UBSan pass (LeakSanitizer disabled in the ptrace environment).

`tools/build_layer_adapter_probe.sh` uses an existing Zig compiler to produce a
private MIPS1 probe. `tools/verify_layer_adapter_native.py` then runs that actual
code through the original examined PS1 KeyOn, installed allocator observer and
Flush in the existing authored instruction model. The probe:

1. Parses a synthetic one-region paired v2 stream and issues a real native note.
2. Confirms the requested pitch reaches fake SPU MMIO via original Flush.
3. Reassigns its voice to an original SE, then schedules the next own note on a
   different private-fixture candidate.
4. Confirms the foreign SE record/shadow/dirty state survives subsequent
   callbacks and stop; delayed post-cancel control is rejected.

Metrics are in `manifests/layer-native-adapter.json`. The model adds tested
little-endian LWL/LWR/SWL/SWR word merges and a checked TEQ divide trap guard for
compiler-emitted instructions. Source executable/core bytes are not rewritten
for this probe. Candidate-mask narrowing and critical-section stubs are confined
to the serialized fixture. This does not prove native interrupt coverage, actual
hardware sound, all native creation paths, or a deployable game integration.

The accepted representative v1 path also passes its unchanged 60-second full
score test: 2297 note calls, zero dropped/stolen, foreign voice23 unchanged;
restart/rebind generations and IDs pass. This is the existing fake-native
regression, not a new audition approval. Production source files are unchanged.

## Reproduction

Run from repository root with existing private prerequisites documented in the
native/release-tail contracts:

```sh
ZIG=/path/to/existing/zig sh tools/build_layer_adapter_probe.sh
python tools/verify_layer_adapter_native.py
python tools/verify_layer_clock.py
```

No script installs software, uploads private media, or patches a playable image.

## Before any user-facing integrated build

Still required: proved runtime timer/queue binding and interrupt coverage,
validated all-song sound/envelope profiles and special source loop/pitch
conversion. Non-loop drain and explicit source-group/silent-timer scheduling
are now implemented in LAYER_CLOCK.md; this does not close the actual commit
cadence or native resource-lifetime gate.
Song mapping and quality tradeoffs remain user requirements, not defaults to
infer. Preserve the accepted representative until a separately reviewed build
lists exactly what changes and which user checks remain necessary.

## Per-voice modulation integration

The optional `sln_state_values` calculator receives event, immutable note ID,
individual wheel-gate state and explicit Q0.32 phase. New notes start wheel-gate
zero; CC1 bit6 updates only already-existing notes/tails in that channel. The
profile decides whether a region uses wheel gating or always-on modulation.
Thus identical event bytes across loops do not accidentally share note-local
state. `sln_refresh` takes a verified timing owner's phase; it does not assume
60Hz or construct a new timer. Cancellation and stale generation reject refresh.
The legacy values callback remains supported and unchanged.

Host checks cover two identical events with different CC1 reception histories,
new-note non-inheritance, inherited release-tail state, explicit phase refresh,
foreign reuse and closure. The MIPS probe additionally executes state-aware CC1
and phase refresh through original Flush, confirms changed own pitch MMIO and
unchanged foreign SE record/shadow/dirty. This is instruction-model evidence,
not proof that the full-game timer is connected.

The source-clock pending-window audit in LAYER_IRQ_BOUNDARY.md prevents enabling
an incorrect direct 60Hz bridge. High-pitch options in HIGH_PITCH_OPTIONS.md are
unselected diagnostic candidates, not newly accepted quality defaults.

A fault-injection review found a post-allocation boundary: native claim/lease
commit may succeed before the first value application fails. The adapter now
retains such a known token for owned-only recovery. Any native-uncertain failure
also latches `unresolved`; cancel may retire the known token but cannot claim a
clean unbound state or permit rebinding. Unknown side effects are never rolled
back. Test-only removal of the conflicting native auto-update field proves known
retirement while the unresolved latch stays closed; this is not an automatic
production recovery or permission to unload sample memory.
