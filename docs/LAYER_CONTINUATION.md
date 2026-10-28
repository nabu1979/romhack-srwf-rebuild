# Layer continuation: source-tick fixture

The isolated `layer_continuation.expand` helper expands a bounded one-to-three
traversal diagnostic (maximum allowed sixteen) without generating audio, tempo,
allocation or runtime callbacks. It consumes already unified native profiles.
Loop membership uses source event order, not merely tick >= loop start: a
same-tick event before the marker must not be replayed. Durations are retained;
gate deadlines may cross one or more loop boundaries without artificial keyoff.
The same-tick ordering of gate expiration and source events is not modeled.

`carried_controls` reports raw last-observed controller/bend values at notes.
Absent values mean unspecified, not zero or source defaults. It is deliberately
not an executable CC model: notably CC1 in the source updates existing slots,
not a persisted channel default for subsequent notes. These raw snapshot counts
must not be described as audible errors or proof of wrong first-pass playback.

The private-input census covers 65 records with three traversals for looped
sequences and one for non-looped sequences. Metrics are stored in
`manifests/layer-continuation.json`; no event payload or source audio is included.

## Runtime connection contract

Before production connection, keep distinct:

1. First-pass/steady note profiles, with source-resolved region IDs and common
   native table. No reinitialization of channel state at a note loop boundary.
2. Independent tempo pointer and Q8 residual. Do not reconstruct tempo from the
   note loop cursor or replay intro tempo at every note traversal.
3. Raw controls versus source-interpreted channel state. In particular a bend
   event resolves against the channel's current program range and stores the
   converted offset; it is not recomputed for each sounding note's instrument.
4. Gate lifetime versus physical voice lifetime. Existing trial note-off drops
   the token and excludes release tails from later CC/bend refresh. Matching
   source release-slot updates needs a retained ownership/generation check until
   that slot is truly reused; never refresh an SE or reused voice by stale ID.

The source note-loop handler at SDDRVS.TSK `0x5546..0x5566` updates time and
sequence pointer only. Original channel initialization is a separate command
path (`0x1c74..0x1caa`). Source hash:
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`.
These are static code findings, not full original-game loop execution traces.
Existing accepted representative music and production driver are unchanged.

### Release ownership implementation boundary

The current `sov_stop_locked` invokes `SVL_RELEASE` (incrementing epoch and
invalidating ownership), clears record `+29`, and invalidates the shadow lease.
Moreover `svs_owned` requires record `+29 == 1`. Therefore simply retaining the
trial note's `live` flag would not enable tail refresh and must not be used as a
shortcut. A separate release-owner proof, including native slot reuse evidence,
is required before changing this safety boundary. Until then the existing
accepted player remains unchanged; audible impact is not asserted.

Verification on 2026-10-28: the host test suite passes 155 tests (1 skipped).
The source-tick census identifies 35 looped records with first-pass gate
deadlines beyond the loop end. This does not count release envelopes.

## Separate note streams

`layer_note_stream.pack` encodes first and steady source-resolved notes/controls
as separate SFSC v2 streams. It deliberately inserts no tempo events; the
independent tempo machine owns those transitions. Converted pitches must be
explicit per (region,key), with no fallback or clamping. Header loop state must
agree with presence of a steady profile. Source program remains source program,
not native lane ID. These streams keep original source ticks; a future adapter
must use explicit first/steady progression rather than infer membership from a
tick-only cursor in the first stream.

The private record31/26 regression checks the first note/control rows exactly
against the prior v2 stream with only tempo events removed. First/steady sizes
are 20892/17738 B and 41226/40401 B respectively. No sample conversion, production
payload replacement or playable build is performed.

The source note/gate Q8 issue-order boundary is separately documented in
[SOURCE_NOTE_CLOCK.md](SOURCE_NOTE_CLOCK.md). This refines the absolute-tick
census above: source issue timing has overshoot and distinct gate/tempo/note
update order, so the census is not itself an ISR implementation. With the added
component tests the host suite passes 165 tests (1 skipped).

The new callback clock and guarded native integration are described in
[LAYER_CLOCK.md](LAYER_CLOCK.md) and [LAYER_NATIVE_ADAPTER.md](LAYER_NATIVE_ADAPTER.md).
They are isolated from the accepted player. Source FIFO issue-to-KON timing is
measured separately in [SOURCE_QUEUE_TIMING.md](SOURCE_QUEUE_TIMING.md); it is not
replaced by an invented constant delay.

The next isolated integration includes dynamic region values with note-local CC1,
source-group/silent timers and non-loop drain. See LAYER_PROFILE.md and
LAYER_CLOCK.md. LAYER_PENDING_WINDOWS.md quantifies why directly batching the
source scheduler into the existing 60Hz commit is not a general solution.
SOURCE_SPECIAL_LOOPS.md establishes source address behavior; HIGH_PITCH_OPTIONS.md
contains unselected diagnostic alternatives, not applied quality defaults.
