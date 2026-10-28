# Source note/gate Q8 boundary fixture

Verified 2026-10-28 against private `SDDRVS.TSK` SHA-256
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`.
[`source_note_clock.py`](../tools/source_note_clock.py) and
[`test_source_note_clock.py`](../tools/test_source_note_clock.py) are isolated,
asset-free boundary fixtures. They are not a full source scheduler, transport
adapter, SCSP player, or change to the accepted production audio.

## Static instruction evidence

The existing authored static formatter was used to inspect these addresses.
This establishes control/data flow, not an emulator execution trace of every
boundary case.

1. `0x4910–491c` visits gate timers before track processing at `0x4924` onward.
   Gate handler `0x4d92–4dfe` reads the owning track's current increment at +0x14,
   subtracts it from the timer at +4, and issues note-off when zero or negative.
   Owner pause bit6 prevents countdown. There are 32 gate records.
2. Track processing updates tempo before reaching `0x4a70`. Therefore existing
   gates use the pre-update increment, while note countdown can use the newly
   updated increment during the same eligible invocation.
3. `0x4a70–4a7c` subtracts increment from note remaining Q8. Zero dispatches via
   BEQ; borrow also dispatches, while no-borrow/nonzero returns via BCC.
4. `0x4ab0–4b18` obtains the next event, shifts its delta by8 and adds it to the
   residual. Zero or negative dispatches another event (`0x4b24`); positive
   returns. `0x4b54` loops back to fetch another event. Thus a single invocation
   can issue multiple zero-delta events, preserving wire order, or catch up
   multiple distinct tick times. Negative overshoot is retained, not discarded.
5. A note registers `durationQ8 + residual` at `0x4aa0–4aa8` or `0x4b44–4b4c`.
   `0x50d8` stores that countdown and `0x50dc` its owning track. Its remaining
   duration follows subsequent tempo increments rather than a fixed wall-time
   deadline. A newly registered expired timer is not revisited until the next
   gate scan, because that scan already occurred earlier in this invocation.
6. Loop marker `0x5546–5566` adds its delta to D1 before restoring the sequence
   pointer. The next event's delta is added to the same accumulator. It does
   not clear an outstanding gate or channel state.

## Input contract and tests

The fixture accepts decoded wire-order `Event(tag, delta_ticks, duration_ticks)`
rows, an optional explicit nonnegative initial Q8 remaining value, and separate
`old_increment`/`note_increment` values per call. A missing duration denotes a
control event. Loop deltas can be explicitly combined with `loop_delta()`; no
implicit loop or tempo simulation is introduced. `snapshot()` exposes call,
next-event position, residual and gate timers for exact assertions.

Seven asset-free tests verify:

- exact-zero due and wire ordering within one call;
- borrow, overshoot retention and catch-up to a positive countdown;
- old gate increment versus newly updated note increment;
- already-expired new gate waiting for the next scan;
- gate-off before note emission and paused snapshots remaining unchanged;
- loop marker delta plus next event delta without state reset;
- bounded-input/capacity/budget failures leaving state unchanged.

Run `python tools/test_source_note_clock.py`.

## Limits

An emitted event means **queue issuance**, not actual SCSP key-on. `0x50e8`
queues commands for later consumption. The known 18-native-sample separation
between two same-tick opening key-ons does not imply different scheduler ISRs.
Queue latency, exact CPU timing, ISR stalls and allocator decisions are outside
this fixture. Tempo processing is supplied separately, not guessed.

The implementation deliberately bounds arithmetic to avoid unresolved signed
32-bit overflow and requires positive 16-bit increments. It refuses timer
exhaustion instead of emulating the native failure path. End of supplied input
is only a fixture boundary, not native song-end/stop behavior. Timers use stable
fixture order rather than claiming native allocation-slot identity. Release
hardware envelopes, note stealing, multiple tracks, source command startup,
loop parsing, and all media handling are omitted. No full-track timing or audible
fidelity claim follows from these tests.
