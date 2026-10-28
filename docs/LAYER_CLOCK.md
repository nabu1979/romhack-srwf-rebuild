# Isolated paired-layer issue clock

2026-10-28. `driver/srwf_layer_clock.c/.h` combines the validated SFSC v2 decoder
with the independent source tempo component. It issues callbacks, not SCSP
writes or measured PS1 audio. Production v1 player, media and Colab are unchanged.

## Contract

- Caller supplies immutable first/steady streams and region profiles, an explicit
  tempo snapshot and explicit note countdown until the first event. No assumed
  startup phase or timer frequency is inserted.
- Only paired, nonempty looping streams are supported. Non-loop song-end
  behavior is deliberately rejected rather than guessed.
- Both streams must share ppqn, loop/end ticks and complete region profile.
  Embedded tempo events are rejected. Steady membership is already resolved by
  source event order by the packer; clock rejects steady ticks before loop start.
- Each eligible update scans gates using the old increment, updates tempo, then
  subtracts the new increment from note residual. Zero/negative residual issues
  events in wire order; overshoot is added to the next delta. Loop-end delta and
  next steady-head delta are accumulated without state reset.
- New gate countdown is `duration<<8 + residual`; a due new gate is not scanned
  until the next eligible call. Gate capacity is **32 expanded layer gates**,
  not a proof of equivalence with original grouped timers or voice allocation.
  Capacity overflow fails and cancels only this generation, never steals voices.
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
