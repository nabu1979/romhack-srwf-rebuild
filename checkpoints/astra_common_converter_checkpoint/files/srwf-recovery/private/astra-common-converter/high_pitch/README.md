# Record 7 high-key waveform candidate

## Result and API

`high_pitch.py::make_record7_candidate(raw_bgm, raw_driver)` returns:

1. A **separate 864-byte ADPCM sample** for source region 13/program 10/key 100.
2. Metadata including the fixed target pitch **4096**, source pitch **0x110a**,
   geometry, encoder settings, error metrics and restrictions.
3. The exact 1,461-frame pre-envelope source waveform before ADPCM encoding.

The algorithm renders the source SCSP waveform at its native output sample rate
before compression instead of resampling the stored PCM to 3/4 length. It uses
the original driver's quantized pitch, SCSP 6-bit interpolation and signed
integer arithmetic. Thus the source high-pitch aliasing is preserved before
ADPCM, rather than replaced by a different resampler's aliasing/filtering.
This is an opt-in **candidate**, not an accepted runtime change.

The original region sample and lower-key notes are not rewritten. The consumer
must add a high-key-only selection/override. Replacing region 13's entire sample
would incorrectly change its other 36 first-traversal notes. No existing
converter, sample bank, profile, driver, media or low-key event was modified.

## Verified source conditions

- Record 7, program 10, planner region/sample 13; relative sample offset 151832.
- PCM8, 7,359 frames, one-shot, unity key 72, fine tune zero.
- Key 100 uses original source pitch register 0x110a, giving Q14 increment 82560
  (5.0390625 source frames per 44.1 kHz output frame).
- No source hardware pitch/amplitude LFO, software PEG/PLFO, FM, shortwave or
  sample-bit XOR is used by this region.
- Four affected first-traversal notes, all channel 10; no channel-10 bend event.
  No affected key-100 note occurs in the steady loop.
- The original tone contains 31,101 bytes after the extracted nominal sample.
  The actual guard byte is available. For this exact pitch, the last access is
  offsets 7357/7358 at interpolation fraction 2/64, so the guard at 7359 is not
  used. Synthetic tests separately exercise nonzero guard interpolation.

`render_oneshot_pcm` is the reusable constant-pitch/no-FM/no-shortwave source
renderer. The record-specific getter deliberately restricts its candidate to the
verified immutable input hashes and key. It does not assume arbitrary bend or
modulation can use the same pre-rendered waveform.

## Differential verification

The test extracts the boundary-correction and complete waveform-fetch/advance
blocks **without changing their text** from the approved pinned `scsp.inc`:

`a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`, source SHA-256
`18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243`.

A temporary C++ fixture uses the actual source endianness helper and zero-FM/LFO
inputs. The authored Python model matches its PCM, address, phase, in-loop,
reverse and access state exactly for:

- **1,462 actual-source frames**, including first disabled frame.
- **345 synthetic frames**, spanning short LEAs, fractional guard reads, high
  pitch, overshoot and one-shot termination.
- **0 differences**.

This is a differential against the approved emulator's source sample path, not
a new Saturn hardware measurement or whole-core audio/EG/DSP equivalence.

## Quantitative comparison (not listening acceptance)

Compared with the exact original SCSP pre-envelope waveform:

| Candidate | Extra ADPCM | Pre-target-interpolation SNR |
|---|---:|---:|
| Source-output pre-render, pitch 4096 | 864 bytes | 21.30 dB |
| 3/4 PCM, linear resample, pitch 15480 | 3184 bytes | 14.20 dB |
| 3/4 PCM, Kaiser-5 polyphase, pitch 15480 | 3184 bytes | 15.40 dB |

The 3/4 alternatives use the **same original quantized source pitch** for a fair
comparison, unlike an ideal-average-temperament approximation. Their target
playback in this comparison uses linear interpolation. The source-output
candidate's ADPCM RMSE is 910.05 and peak absolute error 4264 in signed16 units.
Its 23 padded samples decode to exact silence; the following 28-frame terminal
block is also silent. Source waveform stops at output frame 1461; target block
padding/terminal timing and allocator retirement are not claimed identical.

This limited waveform comparison favors preserving the source's exact
sampled-output behavior. **It does not establish superiority in actual PS1
playback.** SPU Gaussian interpolation still runs at pitch 4096 and may smooth
this waveform; no Gaussian compensation is introduced here. Envelope, gain,
pan, DSP, allocation and actual playback remain separate. Keep source EG key
scaling tied to source key 100/register 0x110a, not the derived sample's pitch.

## Reproduce and private artifacts

```sh
python srwf-recovery/private/astra-common-converter/high_pitch/test_high_pitch.py
```

The existing Python/numpy/scipy and C++ compiler are reused; no new software is
installed. `result.json` contains counts, hashes, metrics and applicability.
`record7-key100.adpcm`, the PCM files, generated source fixture and compiled
oracle are **local-only** and excluded from the source-only manifest.

Runtime adoption and quality choice remain pending. Do not silently substitute
this candidate into the accepted Mio build or treat the ADPCM SNR as user
acceptance. No media or waveform is uploaded by this task.

## Optional compile-plan hook

`integrate_candidate.py::apply_candidate(plans, samples, adpcm, tone, driver,
raw=None)` returns `(plans, samples, adpcm, pitch_overrides, report)`.
It is pure (no input mutation or file I/O). Nonmatching tones, including the
original Mio tone, are identity no-ops. Matching record 7 requires the reviewed
shared first/steady plan and intact sample-bank hashes; repeat application,
unexpected high keys/bend and native/VAB capacity overflow are refused.

For this input it adds region/sample **21**, narrows old region 13 to 0..99,
adds the key100-only region to the relevant native program definitions, and
remaps exactly four first-traversal notes. Steady and other notes stay intact.
The new region retains original unity 72, fine tune and source region offset;
source EG/keyfit calculation therefore remains attached to original key100.
The **pitch override `(21, 100): 4096` must be applied first**. Derived metadata
intentionally omits generic resampling ratios, so ignoring the required override
fails rather than silently producing pitch4097 from the wrong mathematical law.

`test_integration.py` rebuilt the original bank and verified:

- Original sample bytes/prefix hash and all 21 sample metadata entries unchanged.
- 3,347 non-remapped notes and pitches exactly unchanged, including the region's
  36 lower first-traversal notes and 12 steady notes.
- 4,973 packed events compared; exactly four sample/region bindings changed.
- Group bytes, controls, flow and silent-note lists unchanged.
- All 3,351 first/steady notes uniquely match their expected staged VAB sample.
- Ten source-key envelope fits unchanged; nonmatching Mio no-op and duplicate
  application rejection pass.

The VAB selection test uses explicit zero ADSR **for syntax/selection only**;
it does not generate or certify a playable profile. Its old-plan high-note
pitch4096 is likewise solely a structural packing comparator, not a claimed
valid old conversion. The final candidate bank would be 108,304 bytes, subject
to separate runtime reservation/quality checks.

```sh
python srwf-recovery/private/astra-common-converter/high_pitch/test_integration.py
```
