# Diagnostic protocol rationale — superseded by media05 worker protocol

Root later authorized one media05 image using exact
core `f3d8a28828ea4be7cc60d3cb4886e8e2ffdd02cfa1ab1f7e6c3f051289a58258`.
The final worker instructions are ../../media-05/NORMAL_BOOT_PROTOCOL.md. They
require an immediate private PNG and decoded table at EVERY paused snapshot,
not only the first persistent hold described in this earlier rationale.
This rationale itself never grants GUI ownership.

Keep the finite normal cold-boot route and ONE Stop fade -> ONE same-cue Play ->
ONE Next No17 Play. No extra Stop, replay, flag clearing, save state or diagnostic
workaround. Stop fade ending state81, own volumes0/0 and retained flag20 is normal.
Same-cue replay must show a new session/generation and +100 source updates before
attempting No17. Bound the original No17 transition to the existing <=30 seconds
of requested guest execution, and report its limits separately from guest ticks.

## At the first persistent close hold, capture once

Pause normally; inspect only the following authored diagnostic region and the
already authorized minimal lifecycle fields. Save a PRIVATE local screenshot of
the critical displayed rows while paused, plus its hash/path and the displayed
address. A screenshot of these bounded own counters is not a raw RAM/state dump;
do not export memory, a save state or a debugger snapshot. Do not publish it in a
source-only checkpoint. No later reopen merely to fill a missing screenshot.

Exact new region: `0x80238F90` through `0x8023902F` (10 rows /160 bytes). It contains
only MAIN counters, the two 64-byte probes and four padding bytes. Do NOT reuse
media04 diagnostic addresses; use `counter-map/counter-addresses.json`.

- MAIN seven counters start `0x80238F90`.
- Latest probe starts `0x80238FAC`.
- Last actual pre-MAIN blocked probe starts `0x80238FEC`.

Each probe has sixteen u32 fields in this order:
`sequence, phase, frame, generation, reasons, dirty, tracked, force, state,
bank_ready, generic_pending, native_busy, errors, rra_state, consumed, releases`.

Require phase `0x52010000` (pre) or `0x52010001` (post), and an even stable sequence
before/after reading. Untouched zero fields are not a published capture. If one
record is odd because pause interrupted publication, use the other completed
record; retain exact screenshot rather than inventing a value. Last-blocked is
historical: compare its frame/generation with latest, not merely a nonzero value.

Read `reasons` as bit0 !pin, bit1 unknown, bit2 dirty, bit3 tracked, bit4 force.
The masks cover ALL24 slots, eliminating a 24-slot GUI walk. `state` bits0..5 are
held, seq_closed, deferred, closed, stop_requested, RRDfault. `rra_state` bits0..4
are pin, failed, unknown, active, stopped. `bank_ready` is the actual same C
predicate used by the free guard. These are observations, never permission to
free, clear or bypass anything.

If ready is1 but a completed latest snapshot is still held/deferred/closed0 with
nativebusy1 and no fault, optionally capture existing own clock active/reason
from the new map; no additional MMIO read or guest execution is required. Then
terminate and roll back under root's existing protocol, regardless of whether
the cause was identified. No repeated UI command or retry to make it pass.
