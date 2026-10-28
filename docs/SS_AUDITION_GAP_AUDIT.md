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
  bit-weight attenuation. Sequence volume128 is still a declared trial profile,
  not a captured game command. It can materially affect absolute level.
- Source DSP sends exist for 15 regions. The tone mixer specifies six active
  returns with distinct hard-left/right pans; all are absent from this dry host
  audition. This is concrete routing evidence, not proof of a particular reverb
  response. Another bounded task is examining DSP topology.
- The envelope is an explicitly approximate reference model, not measured SCSP
  behavior or the fitted native-SPU ADSR proposal. Release ownership is uncapped;
  original slot reuse can remove tails and change texture.
- Hardware LFO wave/depth/gating are represented, but global oscillator phase is
  a host approximation. Linear interpolation is not SPU Gaussian interpolation.

No further audition was uploaded. Next changes should target these concrete
remaining paths and preserve a controlled comparison, rather than attributing
all differences to codec loss or adding arbitrary reverb/voice stealing.
