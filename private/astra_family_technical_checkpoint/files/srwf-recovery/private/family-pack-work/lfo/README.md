# Record14 fast-LFO qualification — separate from frozen checkpoints

Update2026-10-30: `FAST_EDGE_IMPLEMENTATION_PLAN.md` now supplies a concrete
timer2/IRQ6 **pitch-only** implementation sequence, grounded in the recovered
isolated heartbeat and freshly checked native dispatcher/pinned emulator source.
It is a proposed successor, not an installed timer or a reopened501Hz score
scheduler. `edge_target_model.py` adds nine pure scheduling tests;18 tests total
pass. The clock-only/ownership/timing gates must precede any new SPU write.

## Result

The existing source-model arithmetic is implemented; its **delivery cadence is
not sufficient**. Record14 region13/program11 uses ungated square PLFO code31,
depth7. Its source oscillator is172.265625Hz, with a required edge every128
output samples (344.53125 edges/s). The current production path only supplies
one value per nominal735-sample/60Hz tail.

For exactly matched starting phases, an188,160-sample joint period has:

- Source:1,470 pitch edges.
- Held735-sample model:66 pitch edges, ideal fundamental alias7.734375Hz.
- Wrong target pitch:97,182 samples, approximately51.65% of the period.

`verify_record14.py` independently compares that count with the already pinned-
core-validated `scsp_lfo.py`, including the actual source base pitch and the
converted840/839 sample ratio. All188,160 model positions agree with the new
cadence count. This is **not physical timing or output-audio measurement**. The
735-sample value remains the declared target contract. An actual-game recording
may demonstrate the audible limitation, but cannot make the missing edges exact.

Existing `slp2_native_bind` already reports this limitation correctly via
`SLP2_LFO_ABOVE_60HZ_NYQUIST`; the expected record14 quality flags are15, not7.
The family pack may exercise14 diagnostically, but successful playback/fault0
must not be reported as fast-LFO equivalence or completed quality support.

## Why the existing fixed-sample mechanism cannot simply fix this

The three affected notes have176 live bend events in the first traversal and98
distinct active bend values including their onsets (range0..109). A premodulated
sample played at a changing SPU pitch changes **both** carrier and LFO frequency.
The source LFO instead remains tied to output time. This is a two-clock problem,
not a missing resampling ratio. Existing `SLM_FIXED_SOURCE_TRAJECTORY` explicitly
rejects nonzero bend and active pitch/amplitude LFO; relaxing that guard without
a new rendering representation would introduce an actual wrong-pitch defect.

A pitch4096 per-note waveform with the full bend trajectory baked in would
avoid that time-scaling problem. However, it is not the current source-player
contract: it must also select the free-running starting phase, preserve source
event timing, handle release after gate-off, and define pause/stop/control rules.
The finite construction estimate for the three nominal gate durations is:

- One chosen phase:230,672 ADPCM bytes, before release audio.
- All256 phase variants explicitly stored:59,052,032 bytes, before release.
- Current complete record14 bank:95,088 bytes.

This explicit construction is too large for the SPU bank. It is **not a storage
lower bound or a proof that every compressed/shared representation is
impossible**. A one-phase set is much smaller but resets/approximates oscillator
phase and bakes nominal timing. It must be an explicitly selected new quality
policy, not called a drop-in or exact common-driver fix.

## Smallest unresolved decision

Keep14 diagnostic under the current driver. To complete this feature, choose
either a separately engineered source-edge delivery mechanism with real SPU
timing/ownership proof, or an explicitly phase-approximated fixed-rate phrase
renderer with its own integration and audio-quality gate. Neither is silently
adopted here. Merely raising a callback to about500Hz is not exact:128-sample
square edges also require correct phase and timely hardware delivery. The tests
demonstrate that an88-sample polling interval still differs.

There was no safe small production defect fix inside the existing60Hz value-
delivery contract. No baseline source, existing policy, media, emulator, IRQ,
checkpoint33 or checkpoint106 was changed; no new software or external write
was used. Source math, not host counts, establishes the incompatibility above.

## Reproduce

```sh
cd srwf-recovery/private/family-pack-work/lfo
python -m unittest -v test_cadence_probe.py
python -m unittest -v test_edge_target_model.py
python verify_record14.py --out /absolute/fresh/report.json
```

Eighteen synthetic tests pass. The private-source witness validates the known
original hashes and relevant canonical cache hashes before reporting counts.
Its output contains only finite counts/bounds/hashes, not music/sample arrays.
No original file, generated PCM/ADPCM, compiled binary, media, or RAM/state is
included in this source-only directory's positive manifest.

## Code anchors

- `native-entry-reconstruction/src/common_runtime.c:lpr_clock_tick` advances the
  declared sample clock by735 once per native tail.
- `runtime_lfo_player/lfo_player.c:slp2_native_bind` sets the Nyquist quality flag;
  `evaluate` evaluates the source oscillator at the supplied callback time.
- `runtime_lfo/lfo_runtime.c:slr_next_square_edge` can calculate the next edge,
  but no existing production caller schedules a hardware delivery at that edge.
- `runtime_lfo_bridge/source_metadata.c:slm_source` refuses nonzero bend for the
  fixed-source trajectory mechanism; its metadata validator also refuses active
  LFO in that mode.
