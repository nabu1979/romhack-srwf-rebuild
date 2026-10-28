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
  guessed per-region envelopes or fallback pitches. Dynamic all-song sound
  profiles are a separate prerequisite, not claimed implemented by this bridge.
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
validated dynamic per-region sound/envelope profiles, non-loop song termination,
original grouped-gate capacity semantics and special source loop/pitch cases.
Song mapping and quality tradeoffs remain user requirements, not defaults to
infer. Preserve the accepted representative until a separately reviewed build
lists exactly what changes and which user checks remain necessary.
