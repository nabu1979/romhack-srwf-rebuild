# Isolated paired-layer issue clock

2026-10-28. `driver/srwf_layer_clock.c/.h` combines the validated SFSC v2 decoder
with the independent source tempo component. It issues callbacks, not SCSP
writes or measured PS1 audio. Production v1 player, media and Colab are unchanged.

## Contract

- Caller supplies immutable first/steady streams and region profiles, an explicit
  tempo snapshot and explicit note countdown until the first event. No assumed
  startup phase or timer frequency is inserted.
- Looping streams are paired and nonempty. A nonloop first stream uses a null
  steady stream; source EOF marks note input ended immediately, then gates drain
  while tempo continues. Last gate retirement stops further tempo updates. No
  cancel is issued on natural completion; explicit stop/restart still retires
  the generation and its release tails.
- Both streams must share ppqn, loop/end ticks and complete region profile.
  Embedded tempo events are rejected. Steady membership is already resolved by
  source event order by the packer; clock rejects steady ticks before loop start.
- Each eligible update scans gates using the old increment, updates tempo, then
  subtracts the new increment from note residual. Zero/negative residual issues
  events in wire order; overshoot is added to the next delta. Loop-end delta and
  next steady-head delta are accumulated without state reset.
- New gate countdown is `duration<<8 + residual`; a due new gate is not scanned
  until the next eligible call. With `slc_start_source`/`slc_start_grouped`, an
  explicit byte per wire event identifies source layer groups. One source group
  consumes one of 32 timers, while each layer keeps its own backend note ID.
  Capacity overflow fails and cancels only this generation, never steals voices.
  The legacy `slc_start` wrapper retains singleton-layer semantics.
- Group sidecars come from source `event_order` and verified `layer_index/count`,
  never a guess from identical tick/key. Header and within-group fields are
  validated. Grouped key-off selects all held same-generation channel/key IDs,
  matching source queue identity; other matching group timers still expire at
  their own deadlines. Backend ownership checks remain mandatory.
- Silent no-matching-region source notes are represented by a separate timer
  sidecar with exact `before_event_index`, tick, duration, channel and key. No fake
  note or control is inserted in SFSC. They consume source timers and can key-off
  currently held own same-key IDs. Empty sidecars use null pointers/count zero.
- `on(context,generation,id,event)` returns negative on failure, zero on accepted
  note, positive on an accepted drop. Drops retain conservative logical gates;
  later off must be harmless. Other callbacks use the same generation.
- IDs never move backward on restart; caller supplies an initial watermark at
  least the backend's `last_note`. Invalid start leaves an active old session
  unchanged. Stale-generation step/stop invokes no callbacks.
- Failures and event-budget exhaustion stop the clock and call generation-scoped
  cancel, including partial on failures. There is no silent partial-ISR resume.
- Caller must serialize access; callbacks must not reenter or mutate the clock.
  The backend alone proves native slot ownership and handles actual key-on/off.
- This component has no elapsed-microsecond or frame-rate API. Queue issue time
  must not be described as actual key-on time or full source scheduler fidelity.

## Evidence

Asset-free C tests cover first/steady differing region IDs, same-tick intro
control exclusion, overshoot, old-gate/new-note tempo increment separation,
stale generation, monotonic IDs, transactional invalid starts, callback failure,
expanded-gate capacity, event budget and drop behavior. Strict C99 compilation,
AddressSanitizer and UBSan pass (LeakSanitizer disabled for the ptrace environment).

`python tools/verify_layer_clock.py` uses existing private record31/26 conversion
metadata, without resampling or emitting audio. It compares all issue callback
fields and gate states with the Python source-clock model across 60,000 eligible
calls each. Record31 crosses three note loops; record26 crosses one. Independent
tempo state matches throughout. Off callbacks may be ordered by allocator slot
rather than Python insertion order, so off sets are compared while requiring
all offs before exact wire-order event callbacks. Explicit initial snapshots are
synthetic, not captured startup phases. Metrics only are saved in
`manifests/layer-clock-regression.json`.

This is connection-ready clock code, not a production backend or playable build.

## Source evidence for termination and grouped timers

Pinned SDDRVS.TSK hash remains
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`.
These are static instruction findings, not captured all-song execution:

- opcode83 table entry dispatches to `0x5568` (returns end status1).
  `0x4ad8..4ae4` sets ended bit0 and checks owner timer count+0x20.
  `0x4a68..4a6c` skips note processing after tempo processing.
  `0x4dde..4dfa` stops the track only after its last gate expires.
  `0x504e` updates external track status, not global sound cancellation.
- `0x4b34` queues one source note and `0x4b4c` registers one timer before
  consumer layer matching/expansion at `0x31b6..31dc`, `0x342a..3440`.
  Thus no-region notes still own a timer even though they produce no layer.
- `0x383c..38bc` key-off scans active slots by owner/channel/key. It is not a
  unique note-ID command. `0x3330..3406` allocation does not universally retire
  active same-key slots before a new note; `0x3458..3480` writes the selected
  slot's owner/channel/key. Safe PS1 dispatch therefore selects matching logical
  IDs but still lets the native binding reject stolen/foreign physical slots.

A two-traversal source-note census finds nominal same-channel/key overlaps in
records 13/15/33/42/60/63 (8 events). This is source-tick evidence, not exact
key-on latency. Record31/26 have none, and their singleton/grouped traces remain
identical over 60,000 calls each. No-match first-pass notes occur in records
9/20/26/42 (1/3/3/1); all four nonloop records have no no-match notes.

SFSC byte content is unchanged by grouping/silent sidecars. The record31/26
first note/control regression remains exact. New tests cover 32+1 layers using
2 timers, natural nonloop drain without cancel, explicit retirement afterward,
overlapping same-key group selection, silent timer key-off, invalid merge order,
and two identical same-tick source notes remaining separate groups.
