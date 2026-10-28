# Source bend-word state (isolated verification)

Verified 2026-10-28. This is source-driver semantics, not an audible-quality claim
or a change to the accepted trial player. Tools:
[`source_bend_state.py`](../tools/source_bend_state.py),
[`test_source_bend_state.py`](../tools/test_source_bend_state.py).

## Static evidence

The user's private `SDDRVS.TSK` SHA-256 is
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`.
Offsets below were read with the existing authored static formatter and verified
against this revision; they are not captured execution traces.

- `0x3026–3032`: combine MIDI data bytes and subtract 8192.
- `0x3036–3058`: resolve the **current channel program** and select its bend-range
  low nibble. This selection is at bend-event reception, not per sounding voice.
- `0x305c–30b4`: signed word arithmetic-right-shift/add cases for range codes
  0–13. Code 13 means 24 semitones. Negative arithmetic shifts round down;
  replacing the operation sequence with floating-point multiplication or
  truncation toward zero is not equivalent for arbitrary 14-bit input.
- `0x30b6–30c2`: save the transformed word at channel work area +8.
- `0x14d8–1536`: qualifying slots read that channel word and refresh pitch through
  `0x36a0` when it changes. Note creation also adds the word at `0x368c`.
- Program processing `0x1a28–1a6e` changes the program after validation, not the
  saved bend word. Invalid program values retain the old program.
- Loop handler `0x5546–5566` changes time/pointer only. Do not restore bend state
  to its loop-entry value. Fresh command01 channel reset is a separate path.

The model refuses unverified range codes 14/15 and unresolved external bank
switches. It does not reproduce SCSP pitch-register quantization, portamento,
software pitch modulation, allocator behavior, or release-tail ownership.

## Difference from the existing trial formula

The existing trial stores a raw bend byte and combines it with each sounding
note's region range. Source semantics instead store one already-transformed
channel word. Thus a program change to a different range does not immediately
reinterpret prior bend; a later bend event uses the newly selected program's
range for the channel, including older sounding notes. A synthetic fixture
explicitly detects both cases, and carries an old gate across a loop boundary.
This identifies a generalization limit, not a demonstrated fault in the trial.

## Bounded census result

`python tools/source_bend_state.py --output private/source-bend-state-census.json`
checks the source hashes, reuses the existing validated sequence/layer planner,
and compares source bend words with a per-note-range/raw-bend alternative.
BGM SHA-256:
`97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131`.

Across all 65 records, first traversal and one following loop where present:

- 264,230 source-note onsets: **0 differing bend words**.
- 27,533 active-gate checks at bend events: **0 differing bend words**.

Layer-expanded notes count once per source note. Gates reaching their exact end
are excluded before same-tick events, matching the current scheduler convention;
this convention is not certified as original-driver sub-tick ordering. Release
tails, slot stealing and audible differences are outside this census. No reset
at a loop boundary is performed. Two traversals do not establish every possible
future gate-history state. Zero observed differences is not proof of universal
formula equivalence, and provides no reason by itself to alter production audio.

Asset-free tests: five test methods, every 7-bit value across 14 ranges checked
against exact integer semitone units, every 14-bit value checked for bounded
monotonic output, signed-shift edge cases, program/loop persistence, invalid
inputs, and a positive census fixture that does expose differing words.
Run `python tools/test_source_bend_state.py`. No audio or game media is emitted.
