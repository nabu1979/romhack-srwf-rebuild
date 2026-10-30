# Isolated record9 ORIGINAL-duration capability

`build_converter.py` produces a **distinct** `owned-natural-completion-v1`
certificate and original-duration streams for the isolated RR0 resident diagnostic.
It never edits/relabels the old conditional bundle or bypasses its verifier.
Authenticated canonical-candidate-v3 supplies the byte-verified already-regenerated
sample conversion, because the old example's historical cache path no longer
exists. Normal `build_candidate_profile` and `verify_candidate_bundle` replay all
known RR0 identity, sample-byte, modulation and ADSR eligibility checks.

## Parent build API

```sh
python build_converter.py --out generated # requires fresh destination
python test_converter.py --generated generated
```

Use `generated/all65_assets.original-duration.c`,
`generated/streams.original-duration.S`, and `generated/record9_capability.c`.
`record9_capability.h` defines the two exact eligible region/sample/key/pitch
certificates. Runtime admission must authenticate this capability, selected bank
and source/certificate identities; the string alone grants no native authority.
Static profile/ADPCM/staged VH/source-LFO metadata are byte-identical to the
verified canonical instrument basis. The only wire musical change is 137 RR0
note durations in each first/steady stream. Groups, silent timers, controls,
pitches, unique IDs and onset order/source-update positions are unchanged.

## Verified bounded replay

Actual unchanged source-clock/tempo/stream C runs complete first + two steady
traversals: 119971 eligible source updates, 8537 note onsets, 8536 musical offs,
maximum15 active source-group gates. One boundary carry lacks its later off
because the finite replay intentionally stops there.

Four explicitly synthetic ideal-ENDX delivery scenarios retain at most3 RR0
leases (at most2 after musical gate). The test's88 samples per source step,
delivery delays and ENDX timestamps are **scenario inputs, not runtime facts**.
This is not a native24-voice capacity proof: non-RR0 release tails, foreign sound
and allocator steals are absent. With ENDX never observed, the same finite
traversal accumulates411 RR0 holds; natural completion must retain/fail safely,
while native allocation/recovery is separately tested by the parent diagnostic.

## Preservation / export boundaries

Only authored `build_converter.py`, `test_converter.py`, `trace_clock.c`, this
README and the count/hash-only `converter-tests.json` are source-checkpoint
candidates. `generated/` contains **private source-derived game assets/plans**;
exclude it wholesale from source-only checkpoints, uploads and publication.
`trace_clock.so` is a local test binary, likewise excluded. No media creation,
GUI use, installation, actual SPU/native timing, audio or production acceptance.
