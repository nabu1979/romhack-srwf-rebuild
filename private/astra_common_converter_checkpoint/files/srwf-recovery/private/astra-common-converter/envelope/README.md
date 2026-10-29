# Common F envelope candidate — not audio acceptance

## Result

- The unchanged `D1R=DL=0` subset returns the **exact old result** for 9,951 used record/region/key tuples.
- 359 additional used tuples (39 regions, 28 F registrations) now have a generated, explicitly provisional two-phase candidate, including nonzero D1R with DL0 and source D1 periods longer than 12 seconds.
- Two previous-fit refusals remain: record9 region0/key36 and region9/key60 have RR0. This is a real “no release attenuation” source behavior, not a parameter to clamp to a convenient finite release.
- The event-skipping source transition calculation agrees with the pinned original `RunEG` on **444 trajectories / 102,879,392 samples**. This is extracted-source equivalence, not whole-core PCM or hardware acceptance.
- Naive native two-decay fitting is structurally poor for 117 keys / 14 regions / 10 registrations: source transitions below the SPU sustain-level minimum; 102 of those keys also need a D1 duration longer than the available decay at that selected threshold. These warnings are retained, not turned into a success claim.

## API

`common_envelope.py` exports `timing_plan(env, pitch)` and its alias `native_timing_plan(env, pitch)`. Add the existing `srwf-code-recovery/tools` and this directory to `sys.path`.

Both return `(timing_targets, fit)`. The legacy subset dispatches unchanged. Extended results have:

- `status = CANDIDATE_NOT_QUALITY_APPROVED`
- `source_transition`: exact constant-pitch/global-phase-zero source transition coordinates
- `structural_warnings`: target limitations, if any
- `decay`: selected fields, selection policy, actual/target time and gain errors

No function writes assets or modifies a player. HOLD and loop-start-linked envelopes are refused; none are used in the examined F set. Zero D1R/nonzero DL, an indefinitely held D1 phase not used by F, remains unimplemented in target fitting. RR0 legacy refusal is preserved.

The source event iterator has no arbitrary elapsed-time timeout. Monotone nonattack attenuation increments are at most8, less than one DL band32. A source phase transition uses **pre-update** attenuation and may include one additional D1 update on the transition sample.

For DL0, one source D1 update may be audible. Selecting the fastest target decay only to match its one-sample duration can create an erroneous 50% amplitude loss. The candidate therefore prioritizes the quantized amplitude step, then time, for DL0; nonzero DL retains the previous closest-SL-then-duration policy. Neither is an audible-quality criterion.

## D2 unreachable before keyoff: conditional classification

`gate_phase_proof.py` is a separate, non-mutating feasibility analysis. It does not replace any fit.

For each used nonzero-D1/nonzero-DL key, it calculates:

1. A conservative minimum D1 exit time for any global SCSP phase and arbitrary switching among explicitly possible key scales. It uses the union of allowed clock patterns and the maximum attenuation increment, discarding attack time to make the bound conservative.
2. The maximum gate length in eligible source-service calls, from the actual maximum duration and the minimum source Q8 increment over all tempo segments.
3. The necessary service/latency inequality:
   `gate_calls * source_max_service_interval_samples + target_gate_extra_latency_samples < earliest_D1_exit_samples`.

All actual channel bend words from first traversal and stable subsequent loop are conservatively applied to each key on that channel. This includes out-of-gate values and retained words. Software PEG/PLFO/portamento would prevent this classification. Hardware PLFO changes phase increment, not the `Octave` field read by source key-EG scaling.

The generated `gate-phase-report.json` finds that the 117 structurally problematic keys are conditionally D2-unreachable under the explicit **88-sample source interval +1470-sample gate extension** example. Those values are sensitivity parameters, **not verified all-song timing**. With extension1470 (two nominal60Hz frames), the tightest key requires a source maximum interval below172.2116samples; it is record6/region8. A measured service bound meeting each inequality would justify considering a D1-as-sustain compilation; an unbounded pause, external tempo override, or violated timing bound invalidates it. No such fit was selected here.

## RR0 oneshots

Both record9 refused regions are nonlooping PCM. At nominal pitch, region0 lasts about0.2002s but its shortest gate is about0.0756s, so keyoff can precede sample end. A finite target release is not equivalent: the source keeps the current envelope level after keyoff until the waveform ends. A reusable resolution requires an explicit no-release/oneshot lifetime mode and coordination with runtime voice ownership, not a blanket ADSR substitution. This stage makes no runtime change.

## Target-model limits

The target fitter reuses the existing PS diagnostic envelope arithmetic and independently reset phase counters. It is not original SPU-core execution. Initial source attenuation, shape errors, global-phase differences, live bend/key-rate changes, hardware interpolation, native voice allocation, and audio quality remain separate. Extended candidate generation is not a playable-profile or game-integration pass.

## Reproduce

From the task workspace root, using only existing Python/g++ and restored private inputs:

```
python srwf-recovery/private/astra-common-converter/envelope/test_common_envelope.py
python srwf-recovery/private/astra-common-converter/envelope/gate_phase_proof.py
python srwf-recovery/private/astra-common-converter/envelope/test_gate_phase_proof.py
```

The first run verifies the original core blob before extracting a temporary host oracle. Temporary oracle files are removed. `report.json` contains full private derived metadata; `summary.json` is the bounded aggregate. No waveform, media, VAB, or public upload is produced.
