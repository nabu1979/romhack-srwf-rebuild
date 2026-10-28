# Confirmed-title audition: bounded difference audit

The user's feedback is positive about the conversion direction but explicitly
not acceptance of sound fidelity. This report concerns the private 60-second
host audition, not native PS1 playback or a captured Saturn reference.

## Controlled sample-path comparison

`tools/ss_audition_compare.py` ran three identical copies of the delivered
renderer, substituting only (a) decoded converted ADPCM, (b) its pre-encoding
resampled PCM, (c) original PCM with inverse resampling-ratio pitch compensation.
Controls, envelope model, LFO, timing and interpolation remained identical.
Metrics use the raw mixes before independent peak normalization:

| Difference | SNR | RMS balance change | Correlation |
|---|---:|---:|---:|
| Codec only | 31.83 dB | +0.00071 dB | 0.999676 |
| Resampling only | 27.16 dB | −0.04304 dB | 0.999045 |
| Combined sample conversion | 25.86 dB | −0.04233 dB | 0.998711 |

These results isolate sample conversion; they do not compare with original
hardware and do not certify perceptual transparency. Individual percussion
samples have codec SNR around 19.3–20.2 dB, so localized timbre/noise changes
remain plausible even though overall mix balance scarcely changes. No algorithm
replacement was made on the basis of a mix-wide SNR alone.

Private evidence: `audit_mix_comparison.json`, `audit_codec_per_sample.json`,
three `audit_mix_*.npy` raw mixes and private WAVs. Comparison copies deliberately
retain the delivered renderer's old seam behavior so only sample path differs.

## Confirmed renderer bug fixed separately

Linear interpolation previously returned zero for fractional positions between
the final loop sample and the loop start. It now interpolates those two valid
samples across the seam. Six regression tests cover fractional/wrapped positions,
unchanged pre-loop and non-loop behavior, bounds, and instrument bend ranges.

Over 60 seconds the seam fix changes 11,509 sample frames (0.435%): maximum raw
instantaneous delta 0.10809 full scale, RMS delta 0.00074417, −49.45 dB relative
to mix RMS. Overall balance changes only +0.000052 dB. This is a real sparse
click/interpolation artifact, not an adequate explanation for a broad balance
change. The delivered WAV is unchanged. The new unshared file is
`private/converted_mio_adpcm_audition_seamfixed_60s.wav`.

A second generalization error hardcoded bend range12. The renderer now uses the
instrument's range (including code13=24). Its fix leaves this trial WAV byte-for-
byte unchanged: the trial's range2 instruments do not receive bends.

## Audited source fields and remaining material differences

- Root/fine pitch and loop geometry are retained; original-vs-converted pitch
  differences are small, not an octave/root-key error.
- All 21 source regions use direct level7; no missing per-region direct gain.
- All source SDIR flags are false, FM modulation words zero, and unity-key bit7
  clear. PEG/PLFO are disabled. Thus no overlooked direct-envelope bypass or FM
  carrier path explains this trial's difference.
- Velocity/TL uses the statically traced actual 2.20 integer law and documented
  bit-weight attenuation. Sequence volume128 is initialized by the original map-change path; subsequent
  full-game fade commands remain outside this isolated reference.
- Source DSP sends exist for 15 regions. The original game issues command88 overrides, so raw tone mixer pans are NOT
  the runtime mixer. The verified bank0 reference has return bytes E0×5/EF.
  DSP-only return muting changes RMS from7085.15 to6244.92 PCM units, difference
  RMS2419.02 and wet/dry correlation0.94185; this measures DSP contribution
  for this isolated profile, not the full game scene.
- The envelope is an explicitly approximate reference model, not measured SCSP
  behavior or the fitted native-SPU ADSR proposal. Release ownership is uncapped;
  original slot reuse can remove tails and change texture.
- Hardware LFO wave/depth/gating are represented, but global oscillator phase is
  a host approximation. Linear interpolation is not SPU Gaussian interpolation.

No further audition was uploaded. Next changes should target these concrete
remaining paths and preserve a controlled comparison, rather than attributing
all differences to codec loss or adding arbitrary reverb/voice stealing.

## Executed source-register and timing comparison

`tools/ss_reference_compare.py` asserts both first-note tuples against the
original-driver execution: sample address/loop bounds, pitch, TL, both EG words,
LFO, DSP input and direct pan/level all match the static converter expectations.
First active snapshot is60ms output (snapshot timing includes core buffering).
Native dry audio starts25.102ms later than host audio. This is an alignment
measurement, not evidence that the parser should add25ms to each note.

After initial alignment, coarse10ms RMS-envelope matching suggests progressive
host lag of10/30/50/70/100ms around5/15/25/35/50 seconds. Original-driver arithmetic
is independently proven to use `floor(512000 / floor(tempo_us / PPQN))` Q8 ticks
per scheduler update, rather than ideal floating-point tempo. Trial increments
are742 and651. TimerB reload is01D4. A timestamped original-driver capture
now verifies2496 consecutive88-native-sample intervals after startup. The
approved core directly copies native frames for44100Hz output. Thus steady-state
speed is+0.3114% then+0.1865% versus nominal tempo, consistent with the drift.
`tools/ss_timing_analysis.py` exposes `native_microseconds` for diagnostic
mean-rate timing: first traversal44.848283s instead of44.935027s. Tempo-boundary
accumulator carry, startup stalls and serial same-tick dispatch remain
approximate; nominal source score metadata is unchanged.

The two isolated opening notes have no LFO and D2R0, so their waveform comparison
cannot establish slow-envelope accuracy. All trial regions have D1R0 and DL0;
there is no omitted nonzero first-decay segment in the current host topology.
The approved core nevertheless uses a different attack/rate model from the
MAME-derived host approximation; that is a separate bounded audit. Later raw
waveform correlation is confounded by timing/phase and must not be presented as
an envelope-error measurement. Private results: `source_reference/host_comparison.json`
and `source_reference/timing_analysis.json`.

The isolated opening source-PCM comparison permits a bounded ±30-frame diagnostic
alignment per channel: left correlation0.999461 at1107-frame native lag, right
0.999958 at1089-frame lag. Fitted overall gains are1.3344/1.3403 against the
independently normalized host file. The18-frame stereo alignment difference agrees exactly with captured first
KEYON writes at native samples47883 and47901, confirming source serial dispatch
for these two notes. These results
argue against a major opening sample/tuning error; independent channel alignment
is not permission to time-warp later music or declare overall fidelity.
