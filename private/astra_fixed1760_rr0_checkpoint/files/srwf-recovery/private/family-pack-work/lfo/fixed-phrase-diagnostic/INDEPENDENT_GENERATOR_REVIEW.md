# Independent pitch2048 generator/oracle review

2026-10-30 03:10 UTC findings, recorded03:16 UTC. Read-only investigation of the
existing22.05kHz/pitch2048 prototype, not a later rate variant. **GO for the raw
SCSP supplied-trajectory oracle and filtering stages only. NO GO for claiming
the existing decoded/Gaussian artifacts are exact pinned-SPU reconstruction.**
No production, runtime-fit, media, GUI, listening or whole-F acceptance follows.

## Exact reviewed identities

- generate_phrases.py:
  `2c45220af56a2581d6c1725fb966cb40a4d0cab3e52cfa03b44f708145278ddf`
- source_oracle.py:
  `424ce11fe1eacf23c0fbf44af4135e89ca3fe1f8db8b7347c01145928a255872`
- test_generate_phrases.py:
  `45fc73b86a115cfc823bb45f07c83c56aff64b868aa411157f8c0fd9d23aae1a`
- generated-final/manifest.json file:
  `9f758d63ce63bc2158fc10379a09429608b5f9ad9fc7e0015f44b064ae0e5b43`
- Final manifest internal identity:
  `b114a6299e6ba3781b3729fba9efd61eb17982ac2c1f21161b493051e8b489ce`
- Pinned SCSP core:
  `18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243`
- Pinned SPU source:
  `275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`

All final listed source dependencies matched at review time. Historical
generated-v1 dependencies do NOT match current source and must not be treated as
the current provenance. The linked reviewer confirmed generated-final is used.

## Concrete ADPCM-law defect

generate_phrases.py219..222 calls the shared decode_playback and then computes
bandlimited/Gaussian metrics from that decoded signal. The shared
srwf-code-recovery/tools/spu_adpcm.py20 predicts with:

`(old*a + older*b + 32) >> 6`

But the pinned private-official-source/spu.cpp2033..2040 uses separate signed
product shifts without the rounding constant:

`((old*a) >> 6) + ((older*b) >> 6)`

An independent literal implementation of that pinned law on the unchanged final
ADPCM bytes gives these differences against the saved decoded files, restricted
to each phrase's padded data frames:

|Phrase|Different frames|Max absolute error|RMS error|First mismatch|
|---|---:|---:|---:|---:|
|A|49330|83|10.6657|618|
|B|51435|79|11.2307|86|
|C|62669|83|12.5721|170|

The encoded bytes remain legal lossy ADPCM; this is a concrete target-model/
diagnostic error, not proof that playback is impossible. Correct a local decoder
and regenerate/reidentify decoded/Gaussian diagnostics before claiming pinned
reconstruction. Do not change frozen shared codec/source assets as part of this
review. Root and implementer received this finding immediately.

## Other reviewed stages and limits

No second concrete defect was found. source_oracle.py25..36 authenticates and
extracts the approved boundary/fetch/PLFO source blocks. Its explicit fixture has
no RunEG, TL, velocity, master, pan, ALFO or DSP and keeps raw waveform fetch
through the nominal full tail. It verifies the supplied trajectory, not actual
source sound, physical scheduling or free-running slot history. The chosen
counter0/timer1 and nominal control-before-fetch timing remain approximations.

generate_phrases.py135..155 includes all post-gate bends (A3/B6/C0) through the
65474-frame source release bound; lengths261034/165474/173460 are consistent.
The257-tap symmetric Kaiser9.5kHz filter, centered /2 resample and zero-padding
contract are coherent and explicitly lossy; no normalization/clamp is hidden.
Gaussian indexing at174..199 agrees with pinned KeyOn counter3<<12, four silent
frames and Interpolate's history offset. Per-product>>14 then sum>>1 arithmetic
also matches; its upstream decoded input is the defect above.

Independent19 generator test groups passed in0.638s. Those tests establish
self-consistency and hashes, but do not compare the shared ADPCM law to the
pinned decoder, hence do not close this defect. Old bank95088 plus phrases171488
equals266576 bytes, exceeding stock No17 budget246688; no allocation/runtime-fit
approval is implied. No source, asset, media or GUI state was changed by reviewer.
