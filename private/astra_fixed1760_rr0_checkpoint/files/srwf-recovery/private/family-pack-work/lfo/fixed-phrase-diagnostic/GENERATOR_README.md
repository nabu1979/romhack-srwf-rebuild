# Record14: three half-rate chosen-phase carrier phrases

Private host generation only. No GUI, media, runtime, VAB/SFSC, original inputs,
frozen checkpoints, publication or default-policy changes are performed here.
The existing 95,088-byte bank—including old sample13—is retained unchanged.
`route_plan.py`/routing/VAB/profile work is owned separately.

## Result / consumer interface

`generated-final/manifest.json` is deterministic provenance for these files:

| Phrase | Nominal gate/source44100 frames | Full raw carrier frames | Stored22050 frames | ADPCM bytes |
|---|---:|---:|---:|---:|
| A | 195560 | 261034 | 130517 | 74608 |
| B | 100000 | 165474 | 82737 | 47296 |
| C | 107986 | 173460 | 86730 | 49584 |

The extra **65474 source frames per phrase** use the reviewed scale0 conservative
source release bound, not the shorter fitted native PS release. Appended samples
are171488 bytes; with the unchanged old bank the total is266576 bytes. This is
NOT an actual route/free-list/allocation or reverb/SE coexistence proof.

Consume `phrase-A.adpcm`, `phrase-B.adpcm`, `phrase-C.adpcm` using each manifest
row's authenticated first/steady `route`, encoding lengths and source-event
identity. The separate route proposal appends region/sample/native-program
IDs17/18/19; no mutable runtime ordinal, key-only match or duplicate overlapping
tone is substituted. **Constant SPU pitch is2048 (0x0800), never4096.** These
half-rate stored samples then advance at nominal22050 stored samples per second
on a44100Hz SPU. Do not apply source bend/PLFO again to a baked carrier.

Source program11/channel12/key78/velocity118, CC7/11, pan/master and native
ADSR must remain independently applied once. No musical gain, source ADSR, TL,
velocity, master, pan, ALFO or DSP return is baked into the samples. The source
region's existing bus1 route is not silently reclassified. Native lease/epoch,
KOFF/retained-tail/steal/stop/close ownership is not bypassed or established by
this generator. Natural terminal silence is not an ownership retirement or safe
VAB-close witness.

## Source authentication and exact raw oracle scope

Original BGM/SDDRVS identities, actual first/steady SFSC identities, canonical
reachable source plans and original staged VH are rechecked. Every carrier's
surrounding channel bend context is identical in first and steady traversals.
The real original PCM8 bytes and one actual guard byte are used: sample offset
109850,6487 frames, forward loop4809..6487, unity84. No synthetic substitute,
invented zero interpolation guard, FM, shortwave, bit-XOR, PEG or software PLFO
is allowed. Hardware square PLFO frequency31/depth7, amp0 is preserved in the
source carrier trajectory.

The approved relocated SCSP source exists at:

`private/ss31-reference-recovery/toolchain/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc`

SHA256 `18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243`.
`source_oracle.py` extracts the boundary correction, entire waveform fetch/
interpolation/advance block and GetPLFO/RunLFO methods unchanged into a private
C++ fixture. Their exact block hashes are in the manifest. All **599968 raw
carrier/state frames** match this oracle with **zero differences**; an additional
8192-frame test exercises another explicit phase/timer.

This is deliberately the **pre-envelope carrier path with waveform access left
enabled** through the full extent. It does not run source RunEG or its
amplitude-dependent fetch suppression, because baking amplitude again would
violate the one-native-envelope contract. It is NOT complete source-driver PCM,
actual Saturn timing, original per-slot onset-phase reconstruction, gain/DSP
output or hardware equality.

## Explicit phase and timing assumptions

Every phrase starts with address0/fraction0 and chosen oscillator counter0,
timer1. This is an explicit approximation, not the source's free-running slot
state inferred from key-on, idle history or prior allocation. Other explicit
phase choices can be generated, but they are not silently averaged or fitted.

Bend events are obtained from the authenticated note/control context. Their raw
source frame is `ceil(relative_ticks*tempo*44100/(PPQN*1e6))`, applied before
fetch at that frame. Gate length uses the same nominal conversion. Post-gate
bends are included: A has107/110/114; B has10/8/6/4/2/0; C has none. Every used
base pitch remains EG key scale0; PLFO changes the step without changing Octave
in this pinned sample path. The full raw trajectory is differentially checked
against that actual fetch/PLFO pipeline.

This is nominal **original-source score/EG44100-frame time**, not measured
native physical SPU time. Late KOFF, callback drift, pause, forced stop, changed
external bends/tempo or unbounded delays can outlive a waveform. No arbitrary
1470-frame scheduling margin, shorter native release substitution or universal
clock guarantee is adopted. Such paths need the separately authored fail-closed
or explicit diagnostic policy and lifecycle tests.

## Antialias, encoding and reconstruction

The source carrier is rendered first at44100Hz, retaining the pinned SCSP's
six-bit source interpolation and pitch/PLFO quantization. It is then downsampled
2:1 using an explicit symmetric257-tap FIR: Kaiser beta8.6,9500Hz cutoff, unity
DC gain. scipy `resample_poly` centers the FIR/removes its128-source-sample group
delay; output j is centered at source2j. Zero extension alters start/end edges
and is explicitly recorded. Stopband amplitude at/above11025Hz is at most
1.40701e-5;0..8000Hz amplitude error is at most1.50957e-5. This is proper finite
antialias filtering, not transparent lossless compression or an ideal brick wall.

Quantization is nearest-even signed16. Nonfinite or out-of-range values reject;
there is no automatic clamp, normalization, empirical level fitting or musical
ADSR. Existing `spu_adpcm.encode_oneshot` performs the lossy coding; first block
uses predictor0, data blocks have no repeat/loop flags, and the final16-byte
predictor0 zero block carries end-without-repeat flag1. Every stream is decoded
back and checked through padding plus terminal silence. Block padding can extend
stored duration; it is not a safe lifetime witness.

Outputs include unattenuated raw44100 PCM/WAV, filtered22050 PCM/WAV, decoded
ADPCM22050 PCM/WAV and two44100 reconstruction diagnostics:

- A bandlimited upsampled decoded reference (float64), not SPU interpolation.
- A scalar calculation using the approved pinned SPU Gaussian coefficient
  source SHA256 `275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`,
  its integer per-product rounding, pitch2048, explicit counter prime3<<12 and
  four source-declared native key-on silent frames. No ADSR/gain or whole SPU
  block-fetch/IRQ/voice implementation is claimed by this scalar comparison.

Metrics use registered zero alignment, without shift search or gain fitting.
Decoded-half-rate ADPCM SNR is21.36/22.99/23.55dB. The no-fit Gaussian-vs-source
metrics are poor (about-0.87/0.14/0.59dB), in part because fixed native key-on/
priming phase differs; these are honest waveform diagnostics, not acceptance
scores or an instruction to normalize/retime. The bandlimited decoded
reconstruction also loses real source bandwidth (9.35/14.03/21.58dB). Listening
and actual native source-versus-phrase playback remain separate outcomes.

## Reproduce and tests

No software is installed. Existing Python/numpy/scipy and C++ tools are used.
Run from the workspace root, choosing a new private output directory:

```sh
python srwf-recovery/private/family-pack-work/lfo/fixed-phrase-diagnostic/generate_phrases.py \
  --output srwf-recovery/private/family-pack-work/lfo/fixed-phrase-diagnostic/new-private-output
python srwf-recovery/private/family-pack-work/lfo/fixed-phrase-diagnostic/test_generate_phrases.py
python -O srwf-recovery/private/family-pack-work/lfo/fixed-phrase-diagnostic/test_generate_phrases.py
```

The tests use `generated-final/` and cover actual source/loop identities, raw
oracle agreement, post-KOFF trajectories, explicit phase, antialias suppression/
alignment, signed16 and extent overflow refusal, proper terminal blocks, decoder
agreement, retained full tails, Gaussian source/phase declaration and artifact/
dependency hashes. The normal and optimized complete generation outputs are
also compared byte-for-byte. All original-derived arrays, generated fixtures,
waveforms and ADPCM remain private and must not enter a source-only publication.
