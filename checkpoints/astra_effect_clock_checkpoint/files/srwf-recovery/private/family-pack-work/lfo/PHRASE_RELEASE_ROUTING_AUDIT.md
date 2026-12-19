# Record14: source release and three-phrase routing audit

2026-10-30. Read-only design evidence, not an implementation, generated asset,
SPU-capacity proof, audio evaluation, or authorization to alter the driver.

## Existing identities and event mapping

Current family `prepare_media.py:20` consumes the canonical record14 staged VH
and samples directly. `staged.vh` SHA256 `197ec1a5c6efddb2f649af248e9efde91ede03b9d5ecba3937bf7abc9febaa7c`
has 17 **native** programs, 20 tones and 17 samples. The profile's 15 programs
are **source** programs, not the native count. `native-mapping.json` SHA256
`d5f2e29fa4ddff95ca03dbc5267708eb8c6a566f20ae4da6d006004b4538c55c`
maps region13/channel12 to native13. `build-01/assets.c:42,56` preserves the
source-region association (11,13). Both authenticated streams below have exactly
three region13/sample13/source-program11/channel12/key78/velocity118 notes:

| trajectory | tick / duration | first SFSC event index / byte offset | steady index / byte offset | source event order |
|---|---:|---:|---:|---:|
| A | 962 / 6563 | 83 / 383 | 5 / 79 | 87 |
| B | 12454 / 3356 | 680 / 6476 | 602 / 6172 | 731 |
| C | 43442 / 3624 | 1800 / 18876 | 1722 / 18572 | 2069 |

`first.sfsc` SHA256 `3e9bbc985b0c77a5c8b5b90fbac23ef7d9c4380be6cba817f5dc2129db67fef2`,
`steady.sfsc` SHA256 `fdd5159a43019bcd5e002b8a1eb7567ebd065c48698f7b31aeb5796d4d10fa52`;
source descriptions `shared-plans.json` SHA256 `17a9c524359cf648fcdc7300a1c9272c3f0bd522a086818da9fc71ffa69a9e4b`.
The first/steady note geometry and known channel12 bend trajectories match.
`srwf_layer_stream.h` exposes tick/duration/region/sample but NOT source event
order. Transform exact validated immutable input streams at build time; do not
select by mutable global ordinal, key alone, or duplicate overlapping VAB tones.

One conservative mapping sketch retains the old sample/tone: append derived
regions 17/18/19 and samples 17/18/19; append three one-tone native programs
17/18/19, each keyed 78, source program still 11. Thus VH would have 20 native
programs, 23 tones and 20 samples (+1536 program-tone header bytes), assuming
all existing assets retained. Update both streams and all corresponding region,
profile, keyfit, native channel map, metadata and bank validators coherently;
`srwf_layer_stream.c:sfl_open/sfl_next`, `layer_vab.py:build` and
`native-entry-reconstruction/src/srwf_layer_native.c:sln_bind/sln_on` enforce
these associations. This is a hypothetical route, not a validated new format.
Sample13 has only these three note references in both inspected streams and is
used only by region13 in these plans; it is NOT yet proved safe to delete or
reindex in every bank/reference/lifecycle context.

## Source and native release

Record14 region13 source: AR31/D1R0/D2R0/RR15/DL0/KRS0; forward-looping
sample13 (see `shared-plans.json:first.regions[13]`). `ss_reference_envelope.py`
`worst_release_frames` is the pinned scalar source model's conservative full
attenuation 1023 bound **for constant KRS-derived scale0**, independent of the
global envelope-clock phase: 65,474 44.1-kHz frames = 1.48467 s after KOFF.
This is model evidence, not Saturn hardware timing. The three KOFF base bend
values 104/12/1 map to source pitch registers `0x005c/0x7271/0x71b7`, all
scale0; every listed post-gate bend below also maps to scale0. Do not extend this
to arbitrary external controls, unproven PLFO-to-EG rate coupling, pause or an
unbounded altered timeline.

The post-gate channel12 bends in the first ~2198 source ticks are A: 107,110,114
at ticks7533,7606,7679; B: 10,8,6,4,2,0 at ticks15833,15906,15980,16053,
16126,16199; C: none. First and steady plans show the same events. Omitting
these from the carrier trajectory can change the release sound. This is not a
certificate that other external controls or future changed score events match.

The currently compiled `build-01/profile-14.c` keyfit for region13/key78 is
ADSR1 `0x0cff`, ADSR2 `0x5fec`: exponential PS release rate shift12. Applying
the pinned `rr0/private-official-source/spu.cpp` `VolumeEnvelope::Reset/Tick`
code to its maximum 32767 starting envelope, reset release counter, no later
ADSR edits, reaches zero after 22,264 envelope ticks (~0.50485 s at 44.1kHz).
This is a pinned emulator scalar computation, not hardware proof. Existing
`ss_native_timing_fit.py` source-model minus60dB fit is ~0.61678s versus PS
model ~0.50340s (about -18.38%); it is a threshold fit, not envelope equivalence.
Native KOFF scheduling, key-on phase, physical voice reuse, Gaussian decode,
terminal block, reverb decay and lifetime are separate. A finite waveform cannot
be declared long enough from an envelope rate alone: score-to-SPU clock drift,
late KOFF, pause, restart and controls can exceed nominal gate assumptions.

For arithmetic only, including 16 bytes terminal block and each nominal gate:

| tail assumption | A / B / C ADPCM bytes | phrase bytes | plus old 95088-byte bank |
|---|---:|---:|---:|
| gate only | 111776 / 57168 / 61728 | 230672 | 325760 |
| 22264 native-model release frames | 124496 / 69888 / 74448 | 268832 | 363920 |
| 65474 source-model release bound | 149184 / 94576 / 99136 | 342896 | 437984 |

These are not finalized encoded assets, do not include scheduling slack, and
are not allocation proof. The 400000-byte converter cap is diagnostic, not an
SPU reservation; no claim is made here that the larger bank fits.

## One-voice playback contract to test, not a patch

Render the carrier's prescribed bend/PLFO trajectory at fixed-rate 44.1kHz and
play at SPU pitch4096. Do not bake ADSR or gain and then apply native ADSR/gain a
second time. Keep region13 velocity, CC7/CC11, pan/master and native ADSR; use
existing one-token allocator, `sln_off`/retained-tail handling and guarded steals.
A dedicated tagged calculated-values path could retain source control state and
`slr_claim/advance/retire` of the original free-running oscillator but deliver
constant pitch4096 and zero baked-amplitude correction to `slp2_values`; CC
changes must still refresh gain/pan and stale ownership must fail safely. This
requires new validation and tests: existing `SLM_FIXED_SOURCE_TRAJECTORY`
explicitly rejects live bend/active LFO and must not simply be relaxed. Because
bends are baked, unanticipated controls and time changes need an explicit
fail-closed or quality policy; KOFF/forced stop/SE stealing/pause/reverb and
allocation lifetimes need separate proof.

A fixed chosen initial phase is an **approximation**: `lfo_runtime.c:slr_claim`
advances per-voice oscillator state without resetting it, and prior/idle history
changes onset phase. Nominal gate frame lengths also assume fixed source tempo
and synchronization. Compare source oracle against actual ADPCM/Gaussian/PS ADSR
and obtain a listening decision; do not silently claim exactness or whole-F
support.
