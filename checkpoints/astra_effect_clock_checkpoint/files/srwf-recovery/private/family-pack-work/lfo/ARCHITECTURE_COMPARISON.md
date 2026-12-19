# Record14: finite architecture comparison, not adoption

2026-10-30 02:21 UTC. Existing-source/report inspection only; no implementation,
new assets, media, GUI or hardware activity. Goal remains usable whole-F music,
not silently lowering quality or declaring an architecture impossible.

## Three immutable phrases remain a live option

The 59,052,032-byte estimate in [the cadence report](record14-cadence-report.json)
is **256 explicit starting-phase variants**, not a lower bound for three fixed
phrases. [Its generator](verify_record14.py) and
[size arithmetic](cadence_probe.py) explicitly exclude release audio and native
allocation proof.

Authenticated canonical record14 cache:
[compile-report.json](../../reconstruction-v5/canonical-candidate-v3/cache/record-14/compile-report.json)
pins [shared-plans.json](../../reconstruction-v5/canonical-candidate-v3/cache/record-14/shared-plans.json) SHA256
`17a9c524359cf648fcdc7300a1c9272c3f0bd522a086818da9fc71ffa69a9e4b`
and [instruments.json](../../reconstruction-v5/canonical-candidate-v3/cache/record-14/instruments.json) SHA256
`55c6d23cb6d62cde47fa127534d6d6d221ca33e718b153f5a3c0b5d947613b3e`.

The three gates are 6563/3356/3624 source ticks. With source PPQN 480 and the
existing fixed tempo 324324 us/quarter, their **nominal**, rounded-up 44.1 kHz
lengths are 195560/100000/107986 frames (~4.434/2.268/2.449 s). At 16-byte/28-frame
ADPCM blocks plus one terminal block each, this is 111776/57168/61728 bytes:
**230672 gate-only bytes**. Existing bank is 95088 bytes/17 samples, giving
325760 bytes if appended. The affected old sample is 3712 bytes; subtracting it
would give 322048, but removal/reindexing must be independently validated.

All three use region 13, source program 11, native program 13, key 78, channel 12.
First and steady traversals have the same three gate geometries, onset bends
100/109/62, and identical respective in-gate control trajectories (90/46/40 bend
events). This supports three gate trajectories rather than automatically six;
it does not establish identical release trajectories or starting oscillator
states. Existing source sample is 8-bit PCM, 6487 frames, forward loop 4809..6487;
its current converted sample is 3712-byte ADPCM with 840/839 resampling ratio.

**Fit is not proven.** The 400000-byte converter cap is expressly diagnostic,
not an SPU reservation (`compile-report.json`,
`srwf-code-recovery/tools/ss_convert_layers.py`). Existing evidence does not
establish the native allocator's contiguous free range with resident SE banks,
reverb workspace, allocator bookkeeping/fragmentation and transition lifetimes.
Release audio is absent from the 230672-byte estimate.

A whole-trajectory waveform played at fixed pitch 4096 could avoid CPU edge
delivery and use one ordinary native voice. But all three currently select the
same native program/key, so a new explicit immutable event-to-phrase route is
needed; adding overlapping VAB tones for key78 would not uniquely select them.
Preserve note identity and native one-tone allocation. Disable double application
of baked bend/LFO while retaining intended gain/pan/master controls. The current
[source_metadata.c](../../astra-common-converter/runtime_lfo_bridge/source_metadata.c) intentionally rejects active LFO/nonzero
bend in `SLM_FIXED_SOURCE_TRAJECTORY`; removing that guard is not an implementation.

The existing [lfo_runtime.c:slr_claim](../../astra-common-converter/runtime_lfo/lfo_runtime.c) advances the slot oscillator
without resetting it; metadata says all current F regions have reset_on_key_on
false. Three chosen-phase phrases therefore change/approximate free-running
slot-phase semantics. Even deterministic score-relative phase would not prove
the same phase after other songs, idle time, pauses or allocation histories.
Declare the proposed phase/timing policy and compare/listen explicitly before
quality acceptance. Phrase end, source release, native KOFF/ADSR, forced stop,
pause/resume, SE steals and VAB close must also remain safe and audible as intended.

## PMON has different, concrete integration costs

Pinned official SPU source (SHA256
`275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`):
[spu.cpp](../rr0/private-official-source/spu.cpp), lines 2175..2250 and 2598..2633.
Carrier i uses adjacent previous voice i-1's interpolated, ADSR-scaled sample;
channel L/R gains are applied separately, allowing a gain-muted helper. Thus
PMON supplies per-SPU-sample modulation independent of guest IRQ edge service,
but costs an extra preceding voice, shared mask authority and phase/waveform work.

[Pair review](pmon-screen/PAIR_ADMISSION_REVIEW.md) and
[host report](pmon-screen/host-test-report.json) show that current contracts do
not select adjacent allocations, jointly identify both voices, or synchronously
revoke PMON when either is reused. Stale CPU-token rejection cannot stop an
already enabled hardware PMON bit from modulating a replacement foreign voice.
The present allocator observer advances one epoch; the note API is single-voice,
and a two-token batch is not an allocation/reservation operation. Reserving a
helper, changing steal policy or retrying allocations until adjacent is not
implicitly authorized by a waveform experiment.

[Ideal factor report](pmon-screen/record14-ideal-report.json) already finds no
single exact fixed two-level factor across 98 active bends with the existing
rounded natural carrier base. Best ideal endpoints err by up to 5/3 pitch units
(~2.26/~2.41 cents), before actual ADPCM, Gaussian and ADSR effects. Retuned bases
or bend-dependent levels are other constructions, not disproven by this screen.
The 1792-frame/1024-byte loop is arithmetic only, not validated waveform, seamless
decode, amplitude, native pair availability or source-phase proof.

## Smallest bounded next decision

Do not adopt either route from the timing scout. If a chosen-phase approximation
is acceptable **to evaluate**, a phrase feasibility pass is narrower than building
a PMON pair driver:

1. Audit the exact existing native VAB allocation/load/close and reverb/SE extents
   for record14, including a song transition. Establish real contiguous capacity;
   stop at a documented capacity blocker rather than guessing from 512 KiB or 400000.
2. Verify the three immutable event routes, onset and post-gate controls; bound
   full release lengths. Define a fixed4096 phrase representation, terminal block
   behavior and ordinary native pause/stop/steal/close handling. Report exact full
   bank/header/program/sample counts before claiming fit.
3. Only after those gates, compare one explicitly declared phase/timing policy
   for all three complete phrases against the source oracle through actual
   ADPCM decode/Gaussian/native ADSR, then obtain a bounded listening/quality
   decision. No silent reset-phase acceptance or double modulation.
4. Keep PMON as the comparator: before implementation, define an authorized pair
   admission/pressure policy and synchronous either-member owned-bit revoke with
   foreign-mask/Flush/tail tests; independently test one real decoded modulator
   waveform over the 98 bends and phase/seam cases. Existing host tests are not
   that pair or waveform proof.

This prioritizes closing concrete capacity, routing and quality unknowns. It
does not authorize rendering assets, changing shared allocation, installing a
driver, or treating a record14-only backend as whole-F completion.
