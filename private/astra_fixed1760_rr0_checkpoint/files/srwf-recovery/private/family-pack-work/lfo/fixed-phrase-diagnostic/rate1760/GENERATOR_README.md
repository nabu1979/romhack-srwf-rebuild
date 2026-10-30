# Private1760/55:128 chosen-phase diagnostic

This directory evaluates one smaller representation of the already-authenticated
three record14 carrier trajectories. It does not change frozen2048 files,
original inputs, shared codecs, runtime, media, GUI, production or default policy.
No synthetic source waveform or SCSP oracle is regenerated.

## Frozen source and exact interface

Input: `../generated-final/manifest.json`, SHA256
`9f758d63ce63bc2158fc10379a09429608b5f9ad9fc7e0015f44b064ae0e5b43`,
identity `b114a6299e6ba3781b3729fba9efd61eb17982ac2c1f21161b493051e8b489ce`.
The exact original source/driver, current canonical source plan, first/steady
stream routes, source dependency hashes and raw PCM/oracle hashes are checked
again. The chosen counter0/timer1/raw-address0 phase and nominal trajectories
are reused unchanged, including all post-KOFF bends and65474 source-frame tails.
Frozen source/assets/reports are snapshotted before/after and must be unchanged.

The consuming interface is `generated-final/manifest.json` and
`phrase-A.adpcm`, `phrase-B.adpcm`, `phrase-C.adpcm`. Rows contain the immutable
`route`, exact stored count, encoding extent and target decoder hashes.
`route1760.py` is pinned at
`acad6e85597fff15a53c4a6872ee34853291f3ff3d77b647c43db08fcebf2238`.
The old `half_rate_frames` field, if present in route metadata, is compatibility
only; `stored_frames` is authoritative and the rate is not one half.

| Phrase | Source frames with full tail | Stored frames | ADPCM bytes |
|---|---:|---:|---:|
| A | 261034 | 112164 | 64112 |
| B | 165474 | 71103 | 40656 |
| C | 173460 | 74534 | 42608 |

Appended ADPCM147376 bytes + unchanged old95088 = **242464 bytes**.
This is4224 bytes below the audited original native No17 bank's246688 bytes,
not a captured free-list/fragmentation/reverb/SE coexistence or all-scenes proof.
No old sample is deleted or reindexed by this generator.

**Native pitch is1760**, so the exact sample-rate ratio is
`1760/4096 = 55/128`. Stored rate is18949.21875Hz (`2425500/128`, equivalently
`606375/32`), Nyquist9474.609375Hz. The source-metadata pitch representation
ratio110/181 is a different quantity; it is not the resampling ratio.

No rounded18949Hz stored WAV is emitted: stored and decoded data are PCM16LE
with exact rational rate in the manifest. Only actual44100-rate reconstruction/
Gaussian diagnostics get WAV containers. Native gain, ADSR, pan/master and
ownership remain separately applied once; no source envelope or musical gain,
phase fitting, sample normalization, DSP, or repeated bend/PLFO is baked.

## Explicit rational polyphase filter and latency

The FIR is symmetric14081 taps at the upsampled clock2425500Hz, Kaiser beta8.6,
cutoff8500Hz, unity DC gain. Measured response: maximum amplitude2.415e-5 at and
above9400Hz (below9474.609375Hz Nyquist), maximum amplitude error2.546e-5 from
0..7600Hz. This is finite antialias filtering with real bandwidth loss, not a
brick-wall or transparent compression claim. Signed16 output overflow/nonfinite
values reject; no implicit gain reduction or clipping makes it fit.

Half length7040 high-rate ticks equals128 original source frames and55 stored
frames. scipy `resample_poly` pads128 high-rate zero ticks and removes56 stored
samples, so the centered output j corresponds to source `j*128/55`; nominal
filter delay is removed, not silently added to the musical gate. Zero extension
still changes start/end transients. Reverse bandlimited reconstruction uses the
same high-rate FIR with128:55 and its corresponding centered delay removal.
Phase remains the explicitly chosen source phase, not measured free-running
source allocation/idle history or physical native timing.

## Correct pinned target decoder, separate from encoder model

A critical arithmetic distinction is retained explicitly. The unchanged shared
`spu_adpcm.py` encoder/decoder uses a rounded combined predictor. Approved pinned
SPU `DecodeBlock` separately arithmetic-shifts each predictor product and does
not add32. Its feedback therefore differs, even for identical encoded bytes.
No shared or frozen implementation was edited to conceal this difference.

`pinned_spu1760.py` privately implements the exact target formula and differentially
checks every actual encoded block against an **unmodified extracted pinned
DecodeBlock body**, including reserved shifts13..15→9 and filters5..15→0 in
boundary tests. Source SHA256:
`275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`.
Generated target decode has zero differential mismatches. The original encoder
is reused as a lossy encoder model, but error is reported both for that model
and for the real pinned target decode. Their maximum PCM differences are76/80/79
for A/B/C; actual target-decoded SNR against filtered storage is20.91/22.14/22.38dB.
These are arithmetic diagnostics, not listening acceptance thresholds.

Each stream retains predictor0 first block, no looping/early-end flags, and a
predictor0 zero terminal block with end-without-repeat flag1. Exact target decode
must be silent through terminal padding. All full65474-source-frame tails remain;
no fitted-native-release truncation is used to reduce size.

## Native release and Gaussian timing

The same private fixture extracts unmodified pinned `VolumeEnvelope::Reset/Tick`.
Starting exponential rate12 release at32767 with reset counter reaches0 after
**22264 native envelope ticks**, as previously audited. Source tail65474 minus
that model release is43210 nominal44100 frames. Every padded data extent is at
least gate+65474 and therefore gate+22264. This is a conditional storage/timing
calculation, not a physical bound on late KOFF, pause, drift, key-on skew, steals,
reverb decay, retirement or safe VAB close. A naturally ending sample does not
replace native lease/epoch/retained-tail ownership rules.

Gaussian reconstruction uses exact pinned target-decoded samples and the pinned
coefficient table, separately shifted products, actual1760 accumulation on every
native output sample, initial counter3<<12 and four declared native key-on silent
frames. Fractional phase repeats every128 output frames. There is no envelope,
gain, full native block-fetch/IRQ execution or measured hardware clock claim.

Metrics retain registered zero alignment and no gain/phase fit. No-fit Gaussian
SNR0.48/1.55/2.07dB must not be interpreted as quality superiority: changing
pitch changes how fixed priming/key-on phase relates to the raw source. The
bandlimited reconstructed SNR6.99/11.80/20.55dB also exposes real bandwidth loss.
Listening and bounded actual native lifecycle tests remain separate.

## Fair corrected2048 comparison without editing frozen evidence

`generated-final/corrected-frozen2048/report.json` reads the unchanged2048 ADPCM,
decodes through the same exact pinned decoder and recomputes the same declared
Gaussian trajectory at pitch2048. Its per-clip differences from the old encoder
model are83/79/83 samples maximum. All actual2048 blocks also have zero pinned
DecodeBlock differential mismatches. Original source/ADPCM/manifest/reports
remain unchanged; the correction is a new separate report/output only.

The corrected no-fit2048 Gaussian SNR is-0.87/0.14/0.59dB. The comparison must
remain a waveform diagnostic with explicit bandwidth/phase/startup differences,
not inferred audio approval or a request to empirically time-shift/normalize.

## Reproduce

Existing Python/numpy/scipy/C++ only; no installation or external publication.
Use a fresh child output directory under `rate1760/`:

```sh
python generate1760.py --output new-private-output
python test_generator1760.py
python -O test_generator1760.py
```

Tests cover frozen identities, source/full-tail lengths, rational filter and
latency/phase alignment, alias rejection, signed16/length bounds, all predictor/
reserved-header boundaries, actual pinned decoding, terminal flags, full native
release22264, actual1760 Gaussian phase, exact-rate containers and read-only2048
correction. Complete normal and optimized generation outputs are compared byte
for byte. All original-derived arrays, fixtures, binaries, ADPCM, PCM and WAVs
remain private and must not enter a source-only publication.
