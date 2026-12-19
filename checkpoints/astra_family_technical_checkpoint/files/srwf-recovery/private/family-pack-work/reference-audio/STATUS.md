# Finite original-source / ordinary DuckStation family audio checks

Private only: generated music, score/register arrays and copied third-party source
are not authored checkpoint material. Published33/frozen106 remain untouched.

## Verified source references

All five renders use the unchanged approved fixed SSF harness/core and exact
original driver/BGM. `references-status.json` hashes inputs/core/harness and every
render; 614 positive start-state barriers passed for every record. This is an
isolated reconstructed original-driver reference, not a full Saturn game capture.
The original bank0 mixer is preserved (including record-specific return5), no
commonSE0. Durations:7/8/9=15s,14=40s,61=56s.

Source register observations include four high-key7 onsets, three zero-LEA8
onsets,32 RR0 onsets9,three fast-LFO14 gates,60 pingpong layers61. Exact windows
and geometry are in each record's `feature-coverage.json`.

## Finalized capture comparisons so far

Single global shift only; no timewarp, audio amplitude normalization, or per-event
alignment changes. Raw RMS and frequency-band energies are preserved separately.
Polyphonic window metrics are diagnostics, not isolated-voice quality acceptance.

|Record|Shift seconds|Finite-phrase envelope correlation|Chroma cosine|Affected windows|
|---|---:|---:|---:|---:|
|7|18.98|0.983677|0.836172|all4 high-key|
|8|34.32|0.995685|0.909445|all3 zero-LEA|
|9|10.46|0.925394|0.881543|first8 RR0|
|14|22.04|0.971910|0.862253|all3 fast-LFO|

Finalized capture hashes are verified before reading. Record8 finalization came
from the exclusive GUI worker's message; its attestation is in
`record-8/capture-finalization.json`, without editing the capture directory.

Record7 additional finite diagnostic is complete: exact staged high-key ADPCM
plus pinned SPU decode/Gaussian predicted signature, checked against exact source
pre-envelope signature as positive control. Analysis-only >8kHz highpass finds
four target correlations0.933/0.977/0.780/0.867 against pre-onset controls at most
0.391. First original-source positive control0.644 versus0.285 at register onset
within0.2ms. This supports actual high-key content presence, not full-fidelity
acceptance. All four raw unfiltered correlations are weak; background masking is
important. No WAV is filtered/written by this diagnostic, and local diagnostic
lags never alter global comparison alignment. Do not extend metric searches.

## Pending

Record14 used40s. Known fast-LFO alias and source DSP buses2/4 mismatch are
not cleared by global correlations or fault0. Correct No17 route and actual
record14/quality15 were confirmed; invalid No21 capture is excluded.

Wait for finalized ordinary DuckStation61 capture, compare its already
rendered reference windows. For61, include the long key23 gate around8.9–12.9s
and its later reversal, not just initial onsets. RR0 physical callback interval
and relative KON/KOFF endpoint displacement remain unaccepted; mixed audio cannot
prove KOFF timing after a naturally silent sample. See `../rr0/AUDIT.md`.
