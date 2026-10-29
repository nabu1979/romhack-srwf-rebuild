# F effect input routing: distinguish absent, live, and approximated paths

## Result

All 65 records were inspected, not only the 20 newly failing VAB stages.
There are six distinct source EXB programs. **None of their 128-step programs
selects MIXS0 as IRA, even when XSEL is zero.** Sending a voice to bus0 cannot
contribute to DSP execution/output while that program remains fixed. Such a
voice must be dry in the PS EON mapping; blindly enabling EON would add an effect
that is not present through that source route. Direct sound is preserved.

`effects.py: prove_disabled_inputs(exb)` returns `{bus: proof}` for every unread
input, with full EXB/MPRO SHA256, all observed MIXS selectors/steps, the pinned
core identity and the unchanged-MPRO condition. It does not invent a bus4/2
mapping or change native global reverb. Geometry failures refuse.

Of the parent's 20 effect-blocked records, six have only bus0 as their non-bus1
send and can remove that particular blocker by this proof:
**1,5,6,24,25,29**. Record7 also has an unread bus0 region (7); it previously
failed earlier at pitch conversion. Records8/9/61 have no live non-bus1 send.
The remaining 14 of those 20 use a live input:
**10,18,23,32,35,40,41,45,46,49,52,53,54,62**.
This is routing coverage, not 65 completed playable songs or accepted effects.

## Program families and source paths

| EXB | Records | MIXS inputs / effect outputs |
|---|---|---|
|fx2.EXB|38 records, including31|1,4 / 0,1,4,5|
|fx_03.EXB|10|1,2,4 / 0,1,2,4,5|
|ss07.EXB|12|1,4 / 0,1,4,5|
|ss27.EXB|23|1,4 / 0,1,4,5|
|fx_1.EXB|23 records, including38..59 subsets|1,4 / 0,1,4,5|
|ss40.EXB|49|1,4 / 0,1,4,5|

The name is not the proof; `inventory.json` records full hashes, member records,
all input selectors and effect writes. Its counts and indexes are reproducible
from private originals, without exporting asset byte arrays.

The previous `SCSP_DSP_AUDIT.md` applies directly to fx2: bus1 enters at step0,
bus4 at26; effect writes are 0/1 at23/25 and4/5 at57/59. Bus4 is therefore a real
second processing path, not an alternate spelling of bus1. Other families
change the bus4 program, coefficients and/or delay addresses. In fx_1, writes4/5
occur at49/51. Record10 additionally has MIXS2 at26 and effect2 at53.

The first26 instructions and directly used delay addresses match across all six
families. The directly used bus1 coefficient values match fx2 for ss07/ss27/fx_1,
but record10 changes coefficient13 and record49 changes12/13. A block signature
is recorded; it is not a complete proof against later crossfeed or a promise of
audio identity. Reusing native binary EON for bus1 remains the pre-existing
approximation, not exact reproduction of six source DSP programs.

## Critical mixer caveat

The tone mixer table alone is **not** the final source mixer. The established
isolated-original-driver initialization selects the bank0 mixer and then sends
five original-host command88 overrides: returns0..4 each become `0xe0`.

Records40,41,45,46,52,53,54 initialize return4/5 levels to zero in the tone table.
After those host overrides, return4 is enabled at7 while return5 remains0.
Therefore none may be silently classified as a completely muted bus4 path.
Record35 similarly ends at levels7/0; record49 at7/6; record32 at7/7.
Later game command history or selection of another loaded bank is a separate
reference-context question, not filled in from this one initialization profile.

`reference_mixer.py: expected_words(contract, image)` derives all18 expected
return words from the selected original mixer plus the recorded command order.
It is read-only and checks the selected tone copy hash. Existing record0/37
contracts reproduce the old six-word `[e0,e0,e0,e0,e0,ef]` barrier exactly.
A new record40 reference must **not** reuse that fixed six-word list: its expected
sixth word is different. Derive the positive barrier rather than removing it or
assuming that a failed barrier means the source cannot play.

## Useful bounded source comparisons

Keep the original full/dry reference method, plus a **return4/5-muted** variant
using the existing harness's narrow EFSDL-bit mute command. The subtraction is
a measurement of those returns' contribution, not an unproven claim that no
other path contains bus4 crossfeed. Do not change COEF, global effects, original
sample bytes or tempo in this comparison.

1. **Record32, region7/program4, bus4/IMXL4, fx2**: 218 first-traversal layers;
   first onset around0.707s and last around44.02s on the nominal source timeline.
   Full vs dry vs returns4/5-muted over60s provides a clean new bus4 example,
   using an otherwise legacy-compatible profile after proven LFO elision.
2. **Record40, region10/program4, bus4/IMXL4, fx_1**: 481 first-traversal layers;
   first onset around0.663s, last around82.79s. A120s window covers that span.
   The derived mixer barrier is essential: return4 is host-enabled,5 remains off.
3. **Record10, bus2**, if the separate bus2 question is next: region11/program6
   has51 first layers, beginning around8.34s, with additional bus2 regions16/17.
   The bus2 program is not covered by a bus4 result.

These onsets use parsed source tempo and do not claim exact original-driver
wall-clock timing; the prior audio-cadence investigation already found small
driver scheduling differences. No new audio was rendered or accepted here.

## Validation / limits

- Seven synthetic tests cover unread input, conservative IRA handling despite
  XSEL0, no-send levels, shape rejection and the host-override trap.
- Read-only derivation matches both existing0/37 source-reference mixer barriers.
- Pinned SCSP commit `a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`, scsp.inc SHA256
  `18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243`:
  IRA selection1270–1284, DSP output writes1340, clear of MIXS1466–1467,
  per-voice DSP input1679 and return mixing1686 onward.
- The proof is a fixed-microprogram nondependence result, not full original-game
  state equivalence. An external MPRO change invalidates it; coefficient/mixer
  changes cannot create a missing input selector.
- No media, runtime driver, PS global reverb, source original, or existing audio
  comparison script was changed. All live bus2/4 mappings remain explicit gaps.

```
python srwf-recovery/private/astra-common-converter/effects/inventory.py
(cd srwf-recovery/private/astra-common-converter/effects && python -m unittest -v test_effect_routing.py)
```
