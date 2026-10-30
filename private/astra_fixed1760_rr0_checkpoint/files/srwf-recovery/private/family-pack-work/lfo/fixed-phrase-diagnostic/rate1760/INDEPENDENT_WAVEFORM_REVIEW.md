# Independent rate1760 waveform/model review

2026-10-30 03:24 UTC. **GO for these exact private generator/decoder/filter/
Gaussian model artifacts only. No remaining concrete model defect found.**
Not listening, waveform fidelity, physical timing, allocation/lifetime, runtime,
media, GUI, default admission or whole-F approval. No code/assets/media/GUI were
changed by reviewer; this note is separately authorized private documentation.

## Exact identities

- generate1760.py:
  `69f71f99c258fc104d2bd81cf0450f4146e660cc8f290cb2111a1e0699bc529f`
- pinned_spu1760.py:
  `5ba2dd2a0948bf5276085da7ad10e3a6d92b5e7ce756e06c9dc75e25a95a1035`
- route1760.py:
  `acad6e85597fff15a53c4a6872ee34853291f3ff3d77b647c43db08fcebf2238`
- Final test_generator1760.py:
  `e331c62912d12b0d5ccf10c6071034933d7e5fa9e0ba1c8086e895b718c062d6`
- generated-final/manifest.json file:
  `0b3fe3012d8e13970b5496622790fe4fb47142d51447b63035ce38e43c59e795`
- Manifest internal identity:
  `70ea0cb08c50e39c1bfb3ac8d309273025a3a1c85b589df3396b53a7d81574b4`
- Pinned SPU source:
  `275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`
- Read-only corrected2048 report file:
  `46fafe132af8c194886c0f644207f5931a4e027ca3d3b1f79016daa71aba237a`

## Independent evidence

1. All19 generator groups passed independently normally (1.088s) and under -O
   (1.021s). The subsequent test-only addition resets every filter/shift/history
   combination independently; that changed group was rerun normally (1.847s)
   and under -O (1.775s). It covers16 filters×16 shifts×3 starting histories,
   plus propagated-header streams. Generator/helper/artifact bytes did not change.
2. A fresh temporary C++ oracle was independently extracted/compiled from the
   authenticated unchanged DecodeBlock and VolumeEnvelope Reset/Tick bodies.
   Its source/fixture/release identities match the manifest. All actual1760
   encoded blocks match it exactly: A112196, B71148, C74564 decoded frames,
   total257908, zero mismatches including terminal blocks.
3. An independent STATEFUL block-window/counter Gaussian replay, rather than
   the generator's flat-index helper, matches every saved output frame:
   A261034, B165474, C173460, total599968. It verifies block crossings, pitch1760
   carry,128-frame fractional cycle, initial counter3<<12 and four silent frames.
4. All46 saved normal/-O complete output files are independently byte-identical.
   Manifest/dependency hashes and the frozen2048 before/after snapshot match.
   Reviewer did not regenerate the full encoded assets or create media.

## Model reasoning and corrected defect

The prior2048 defect is corrected locally: predictor products are shifted
SEPARATELY with no +32, each decoded sample is clipped as the pinned source does,
reserved shifts13..15 map to9, and filters5..15 use zero predictors. No frozen
shared codec was changed. The encoder's older approximation remains explicitly
separate; both its error and exact target-decoder error are reported instead of
mislabeling it as pinned decoding. Corrected2048 diagnostics live in a new subtree,
while frozen2048 evidence remains intact.

The reused raw source/oracle is hash-bound to the previous manifest
`9f758d63ce63bc2158fc10379a09429608b5f9ad9fc7e0015f44b064ae0e5b43` and its
original routes, phase0/timer1 and post-KOFF bends. It is still pre-envelope raw
fetch/PLFO evidence for supplied nominal trajectories, not captured source sound
or free-running physical source-slot history. Full65474-frame source tails remain.

The new physical storage ratio is exactly55/128, giving18949.21875Hz and native
pitch1760; it is NOT the separate metadata representation ratio110/181. The
14081-tap symmetric unity-DC Kaiser kernel is defined on the2425500Hz upsampled
grid, cutoff8500Hz, passband≤7600Hz, stopband≥9400Hz below stored Nyquist9474.609375Hz.
Group delay7040 upsampled ticks equals128 source frames/55 stored frames and is
removed by the documented polyphase alignment. Zero-extension boundaries and
bandwidth loss remain explicit, with no musical normalization or phase fit.

Gaussian signed arithmetic uses each product>>14 and final sum>>1, matching the
pinned table implementation. These are scalar waveform outputs without native
ADSR/gain/block-fetch timing or actual SPU execution. Pinned native rate12
exponential release reaches zero after22264 ticks from32767/reset counter,
consistent with retained ADSR2=0x5FEC; it is not hardware or reverb retirement.

## Limits retained

Samples242464 bytes (retained95088 + appended147376) are a size, not an actual
free-list/SE/reverb/24-voice allocation proof. The nominal43210-frame difference
between source and native scalar release is NOT a measured KOFF allowance.
Late KOFF, pause, drift, key-on skew, steals, sample-end, close/unload and physical
clock remain integration/diagnostic conditions. Chosen phase, source timing,
ADPCM/Gaussian/bandwidth loss and existing envelope/gain approximations remain
unaccepted quality differences. This review does not approve another pitch/rate
variant or transfer any prior listening approval.
