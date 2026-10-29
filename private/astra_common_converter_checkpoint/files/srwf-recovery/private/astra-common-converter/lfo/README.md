# F common LFO: exact source arithmetic, no silent runtime promotion

## Result

- Self-authored `scsp_lfo.c/.h/.py` implements all 32 frequency codes, 4 waveforms,
  8 depths, timer/counter progression, FNS-dependent pitch addition, and the
  source order **PLFO → RunLFO → LFSR clock → ALFO**.
- `verify.py` extracts only the relevant functions from the already-approved,
  pinned local SCSP core. 16,777,216 pitch cases, 8,192 amplitude cases,
  32,768 state advances, and 200,000 sample/order cases agree. Python/C agree
  on 20,000 state/sample cases; 100,000 rational target-pitch cases agree.
- Existing Zig cross-compiles the authored module for MIPS-I: 2,004 text bytes,
  zero data/BSS, no unresolved external symbol. No runtime performance or game
  integration is claimed. The 14-bit quotient avoids a `__udivdi3` dependency.
- `lfo_usage.py` proves a separate, exact simplification: a wheel-gated region
  whose used channels have **no CC1 bit6 ON command anywhere in either first or
  steady traversal** can never acquire active modulation depths. Its source
  depths may be elided for this immutable stream without changing sound.
  This condition is deliberately more conservative than checking only notes'
  gates: it also rules out enables reaching release tails or loop carry.
- That proof reduces used-region legacy LFO refusals from **87 regions / 42
  records to 51 regions / 28 records**, without a new oscillator approximation.
  Of the old all-region feature gates, this alone admits seven additional
  records (32,33,40,43,44,55,60); actual profile/VAB generation belongs to the
  parent batch. It does not certify sample conversion, envelopes, effects,
  runtime voice coexistence, or audio quality.

## API / integration contract

`slfo_decode` accepts the original SCSP hardware word at tone offset +20, **not**
legacy `slp_region.lfo`'s repacked word. `SLFO_ENCODING_VERSION=1` distinguishes
this new source model; keep the accepted legacy profile evaluator unchanged.

`slfo_state` contains one 8-bit counter and 16-bit countdown. Supply source
oscillator state explicitly. `slfo_advance(state, config, elapsed_samples)`
advances a constant configuration in O(1). Frequency writes preserve the old
countdown; the new period applies at its next expiration. Timer=0 wraps as a
uint16 value, and is not assumed invalid. `slfo_power_reset` models emulator
power reset only; do **not** call it at note-on or song loop boundaries.

`slfo_sample` advances one source sample and gives additive PLFO, ALFO
attenuation and exact source phase step in Q14. `enabled=0` masks modulation
(depths) but still advances oscillator state, matching wheel gating. Supply the
current original `source_pitch_register` after any bend, because PLFO depends
on FNS; deriving it backward from rounded SPU pitch is not equivalent.
`slfo_spu_pitch(step, ratio_n, ratio_d)` then applies the sample resampling/root
ratio and rounds to the target register. An out-of-range result is explicit,
never a clamp or note deletion.

Noise arithmetic takes the caller's global LFSR at the relevant slot. The
module does not infer source slot identities or noise history. No F used
region selects noise, but its arithmetic is covered by the oracle.

### Why the existing phase argument is insufficient

The current `phase += microseconds * 26415` is a wrapping Q0.32 phase for one
approximately 6.15 Hz oscillator. After wrap, that value alone cannot recover
elapsed time or another frequency's phase. Removing the frequency gate while
using it would make all frequencies wrong. A versioned candidate must pass an
explicit source-sample clock or advance explicit oscillator state. This does
**not** require changing the emulator or automatically reopening the abandoned
501 Hz transaction/rollback work.

The source core advances each physical slot's oscillator even when no note is
sounding. Its key-on block does not reset LFO counter/timer. All used F tone
reset bits are zero. Exact phase therefore depends on physical-slot history;
per-song or per-note zero phases are explicit approximations, not source facts.
The old decoder name `reset_on_key_on` is misleading: source bit15 is a held
reset control, not a hardware key-on trigger.

### Cadence and legacy-model differences

All used modulated regions: 177, 37 distinct configurations, no noise/reset.

| Code | Exact core Hz | Used regions | Wheel-gated / ungated |
|---|---:|---:|---:|
|12|1.3892389|1|1 / 0|
|18|3.9151278|1|1 / 0|
|19|4.78515625|19|17 / 2|
|20|6.15234375|129|128 / 1|
|21|7.177734375|19|19 / 0|
|22|8.61328125|3|2 / 1|
|25|17.2265625|4|4 / 0|
|31|172.265625|1|0 / 1|

Record14 region13/program11 is ungated square PLFO depth7 at 172.265625 Hz,
three key78 notes in each traversal, gates 6563/3356/3624 ticks, with many live
pitch bends. A 60 Hz update path cannot reproduce this oscillator (ideal
fundamental alias is 7.734375 Hz); slower square/saw harmonics also exceed
30 Hz. This one region requires a separate demonstrated rendering/cadence
solution or explicit quality decision. It must not be reported as supported
just because its fields now decode. A simply premodulated sample played at a
changing SPU pitch would incorrectly change LFO frequency with bend.

Even the old depth4 subset is not output-equivalent to this exact core model:
at FNS0, core triangle depth4 spans -27.264 to +25.176 cents, whereas the old
profile's `32768 + shape*8` approximates roughly ±55 cents. Core depth5 spans
-54.964 to +51.633 cents. The former human-readable `PITCH_CENTS` table is not
a tested implementation of this pinned core. Keep new source math candidate-
versioned; do not silently change the user-accepted nine-profile baseline.
These are core-model facts, not fresh Saturn-hardware measurements.

## Evidence

- Approved `ssfplay_tools` commit `a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`.
- `scsp.inc` SHA256 `18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243`:
  register decode 459–466; LFO functions 1072–1149; note-on 1486–1503;
  oscillator/sample order 1627–1650; power state 123 and LFSR seed 152.
- Original SDDRVS SHA256
  `59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`:
  34ae–34c0 writes raw LFO word but ANDs `ff18` when tone byte14 is negative.
  Existing audited CC1 handler 2cc6–2d04 uses input bit6 and existing voices,
  not persistent modulation for future notes (`SS_SOUND_SEMANTICS.md`).
- `inventory.json` records each used region, source word, exact frequency,
  first/steady counts, used channels, and CC1 ON witnesses. Gate-window counts
  are explicitly not used as the tail-safe elision proof.

## Reproduce / boundaries

```
python srwf-recovery/private/astra-common-converter/lfo/verify.py
python srwf-recovery/private/astra-common-converter/lfo/inventory.py
python srwf-recovery/private/astra-common-converter/lfo/check_mips.py
(cd srwf-recovery/private/astra-common-converter/lfo && python -m unittest -v test_lfo_usage.py)
```

No existing tools, profile, trial media, GUI state or accepted output was edited.
`generated/` contains local compiler products and extracted third-party oracle
text; it is **not** part of the authored source-only handoff. Source math and
reachability proofs do not imply accepted sound, whole-source allocator phase,
DSP equivalence, SPU capacity or timing adequacy.
