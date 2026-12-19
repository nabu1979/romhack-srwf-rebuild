# F live DSP2: checked unsaturated gain/matrix candidate

## Decision / scope

A concrete low-resource path exists. Do **not** send DSP2 to native EON. Retain
canonical 51/14 admission and record10 refusal until a separately named policy
is implemented, independently reviewed, and played. Proposed opt-in name:
`checked_memoryless_dsp_linear_matrix_v1`.

The backend is selected by authenticated DSP program/topology/coefficient and
source bound evidence, never by a hardcoded record number or selected onset.
Record10 is the currently identified source matching this backend. Existing
bus1 and the separately explicit bus4 policies stay untouched.

No runtime, original, canonical cache, game media, GUI, or frozen checkpoint was
modified in this investigation. All music, register traces and derived tables
under this directory are private and must not enter a source-save capsule.

## Source-supported transfer

Original `fx_03.EXB` SHA256
`c26a4bd211dc814e9b3ad865ebfe13df3fe9aafd4870ef14b26d3eb26897189d`,
steps26..53 read MIXS2 and write EFREG2. The path uses no
external RAM delay, crossfeed, variable address, Y_REG or oscillator. The TEMP
values it reads are overwritten earlier in the same path/sample. It is a shared
memoryless saturator, distinct from bus4's filtered delay.

The exact reduced integer model is:

```
x = sat24((signed20(MIXS2) * 16 * 4095) >> 12)
repeat 11: x = sat24(2 * ((x * 3727) >> 12))
x = sat24((x * 1966) >> 12)
x = sat24((x * 4095) >> 12)
EFREG2 = x >> 8
```

The underlying coefficient words are interpreted by the pinned core's actual
COEF write path (`scsp.inc:813`, shifts by3), not treated as Q15 directly.
The exact model matches **927,423 pinned-core replay samples with zero error**.
Its unsaturated MIXS2 integer interval is **[-723,723]**; output plateaus are
-15725/+15724. In the unsaturated interval, its real-valued gain is
**21.737787756880024 per MIXS2 unit**. Omitting DSP arithmetic floors introduces
between -4.961 and0 EFREG units of error over that entire interval. This number
excludes upstream voice/TL quantization and target interpolation/EG differences.

The source's per-slot input is post-EG/TL, mono and independent of direct pan:
`MIXS[bus] += signed16(sample) * 16 / 2^(7-IMXL)`, with a20-bit accumulator.
For the encountered IMXL4 and7, that is exactly2 and16 per signed16 sample.
The original bank0+five-command88 profile sets return2 to level7, center.

## Bound, not an assumption of linearity

`interval_bound.py` derives first+five steady traversals, carrying CC7/CC11 state
through every loop boundary. It separately verifies the complete channel end
state fixed point and derives loop length88320 ticks from actual loop markers.
Every legal compressed bend of every used bus2 key gives source key-EG scale0.
Source RR12/RR18 therefore have conservative maximum update gaps128/16 samples,
minimum attenuation increment1, and finite full-release bounds130946/16370
samples. Gates are assigned envelope attenuation0 (maximum amplitude); release
attenuation is bounded below independent of global EG phase. The original tone EG-bypass bit is clear and all non-wheel-gate
byte14 flags are zero. No tail spans a whole loop. Periodic continuation is consequently covered under the same timing
and control conditions; checking six traversals is not itself the proof.

Use of the **entire signed16 PCM range**, not favorable sample phases or a
finite waveform search, gives:

- first-traversal maximum absolute MIXS2 bound: **672**;
- each steady traversal: **544**;
- total bound remains672 when every onset and KOFF is independently widened by
  ±735,1470,2940 or4410 samples (up to±100ms);
- margin to the unsaturated interval: **51 MIXS units**.

The first paired layers have source TL171, IMXL7 and at most336 input units each.
The repeated paired layers have TL175 and at most272 each. The other bus2 region
has note-specific bounds54..108, source TL149..165 and IMXL4. The bound includes
all overlapping notes and conservatively decaying tails; it does not count only
currently gated notes or rely on a PS24-voice steal to stay below the limit.

**Conditions, not yet a physical-clock certificate:** fixed source BGM/DSP,
BGM-only bus2, original return2=e0, sequence volume≤128, ordered score controls,
no extra external tempo/volume/bank changes or missed KOFF, and the stated
endpoint-error contract relative to one globally shifted nominal score timeline.
A source SFX feeding the same bus2, a different loaded mixer, or an unbounded
pause/tempo change is outside this certificate. No new IRQ/timing prerequisite
is silently declared solved. Source/target timing qualification remains with the
common clock work; the generous100ms bound should be checked against that
existing evidence, not turned into a new broad research project.

## Candidate target equation

For each certified region, before rounding its very small ordinary voice gain:

```
left  = TL_ALFO_gain * (direct_left  + input_scale * G * return2_left)
right = TL_ALFO_gain * (direct_right + input_scale * G * return2_right)
```

Direct pan remains source/CC10 controlled. Return pan remains independently
specified by the checked mixer; never pan the return with the voice's direct
pan. With current source state, resulting scalar matrix rows are:

|Source region|Left coefficient|Right coefficient|
|---|---:|---:|
|11|44.475575514|44.475575514|
|16|348.804604110|347.804604110|
|17|347.804604110|348.804604110|

These IDs describe evidence, not runtime selectors. The implementation uses the
source region mapping produced by reachability pruning and a per-region sidecar.
Only one CC10 command occurs on the affected channels: channel6=center before
its first bus2 note; channel14 retains the two source hard pans across loops.

`gain_matrix_probe.c` demonstrates bounded unsigned32 arithmetic. Q16 coefficients
are applied to the gain mantissa **before** exponent division, avoiding the
mistake of multiplying already-truncated `svs_values.left/right`. It rejects
out-of-headroom profiles without modifying output, rather than clamping them.
For all nine used source TL states, ALFO attenuations0..254 and both master
components0..127, **298,355 arithmetic cases pass**. Highest certified native
voice volume is **3647/16383** (region11 max1199). Both master endpoints, asymmetric
masters and zero are covered. Independent arithmetic rounding is tested against
the rational formula. The helper introduces no64-bit multiplication helper.

Resource change: **0 extra voices, 0 ADPCM bytes, 0 SPU work RAM**. The record's
unchanged sample bank is106800 bytes. Original sample, pitch, score, note groups,
LFO/bend, EG data and allocation decisions remain unchanged. This does not by
itself prove the whole game's SPU allocation or mixed-output headroom; those
remain the normal512KiB/24-voice/SE-voice coexistence gates.

## Small production-diff plan (not yet executed)

1. **New converter-side module** with an explicit policy argument and a checked
   DSP semantic certificate. Pin original EXB/MPRO/COEF identities and verify the
   memoryless path's decoded def-use topology. Derive its real-valued gain and
   exact saturation threshold from source; bind the certificate to tone,
   sequence, driver, first/steady plans, mixer profile and bound settings hashes.
   Recompute evidence; do not trust a caller-supplied JSON `pass=true`.
2. **New sidecar descriptor** per affected runtime region: policy/schema version,
   checked direct/return routing and Q16 gain coefficients, minimum admitted TL,
   source model identity and bound certificate identity. Unknown live buses still
   refuse. If no sidecar is selected, old profile/descriptor behavior is identical.
3. **Explicit VAB stage**: certified DSP2 regions have native EON off *because
   their wet contribution is now in the volume matrix*, not because DSP2 is
   declared unread/dry. Preserve existing bus1 EON and explicit bus4 choices.
   Fail if certificate missing, changed program/coefficients/mixer, exceeded
   control/headroom bound, unsupported release/side effect, or unknown input.
   The existing default `stage_vab`/`build_record` remains unchanged initially.
4. **Small runtime calculator extension** beside `runtime_profile/layer_profile_v2`:
   a new `slp2_values_with_effect` entry shares existing validation/pitch/keyfit/
   TL calculation and calls a pure matrix arithmetic helper at the current
   `raw=gain(tl*4+amp)` boundary. Legacy `slp2_values` remains byte-identical or
   has its original body untouched behind a separate null-policy path. Do not
   postmultiply already-rounded `svs_values` and do not add a second ADSR/LFO.
5. **One caller seam** in `runtime_lfo_player/lfo_player.c` selects the calculator
   through an immutable per-profile effect sidecar bound at player init. Its
   synthetic init tests also exercise source-control minima/maxima. Common-entry
   catalog descriptors carry the sidecar only for certificate-matching profiles.
   Ownership/generation checks and the native transaction/Flush remain unchanged;
   all volume writes must continue through the same owned-voice route.
6. **Independent review before audio/media**: review the certificate, interval
   proof and runtime arithmetic/diff. Do not alter the frozen33/106 closures or
   silently replace current canonical caches. Keep generated candidates private
   in a fresh stage with explicit new quality-policy flags.

## Required small tests / integration gates

- Reject one-bit EXB/MPRO/COEF, return pan/level, sequence, driver or certificate
  tampering; reject unidentified live buses and source changes invalidating the
  bound. A new unrelated registration with matching semantics may qualify only
  by recomputing its own bound, not by borrowing record10's note count.
- Test source exact transfer against the pinned-core trace, boundary723/724,
  positive/negative quantization, absent crossfeed, and failed bound/headroom.
- Synthetic overlap controls: KOFF tails, controller changes during release,
  cross-loop tails, different channel state, reordered notes, missing KOFF,
  sequence-volume increase and external mixer invalidation. Fail safely.
- Existing51 VHs and all noncandidate profile outputs byte-identical; existing
  13 bus4 diagnostic pairs retain their exact identities. Record10's sample bank,
  first/steady streams, groups, controllers, keyfits and original inputs unchanged.
- Host common regression, ASan/UBSan, immutable descriptor lifetime/rebind/reset,
  disabled policy and invalid-policy output-preservation; MIPS-I link/opcodes and
  no new64-bit helper; native API/ownership tests then the existing same-driver
  standard-DuckStation source-bound/audio and stop/restart/SE/voice checks.
- Internal listening comparison: full source vs source return2-muted; native
  matrix vs native DSP2-off control, same driver and all other policies fixed.
  Do not send this as another user demo. Include it in the eventual single F
  replacement build's existing SoundTest acceptance after current music work.

## Measured audio and residuals

The unchanged original-driver harness full/return2-muted20s pair each passed614
positive DSP/mixer barriers, with all originals/tool hashes rechecked. The first
2s (paired layers) difference RMS1525.75;8–12s region11 difference RMS375.83;
whole20s difference RMS556.99. These are raw mixed-output differences, not
per-voice quality scores or perceptual acceptances.

The separate pinned-core register replay proves the reduced DSP function exactly,
but does **not** reproduce all original-driver PCM:82.22% samples match at zero
shift, RMS error498.51. Do not present replay input observations (max384 during
20s; no saturation) as a fully exact original-driver waveform. The conservative
analytic bound does not rely on that equality. No shift fitting/timewarp/gain
normalization was used.

Important capture caveat: pinned `sound.cpp` scales post-SCSP PCM by27/32, so a
WAV ceiling27648 can conceal earlier SCSP clipping. The20s replay has1607 clipped
SCSP output channels even though the WAV has no±32767 samples. Return subtraction
therefore is not an exact extracted stem where mixed output clips. Compare
contributions with this caveat and do not use WAV-only clipping counts as proof.

Residual target differences remain explicit: source post-envelope integer
quantization is not reproduced by continuous SPU voice gain; source integer DSP
floors (max4.961 EFREG units) are omitted; one source-sample wet latency is omitted;
existing source→SPU sample interpolation/ADSR/LFO/binary bus1 approximations
remain. Input-bound success is not exact SCSP equivalence or listening approval.
Do not compensate unknown differences with empirical gain normalization.
