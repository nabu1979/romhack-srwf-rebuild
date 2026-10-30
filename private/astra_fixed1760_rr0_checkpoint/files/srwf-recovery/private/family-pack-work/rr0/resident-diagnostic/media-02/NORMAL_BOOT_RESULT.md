# Corrected RR0 ENVX diagnostic — bounded normal-flow result

2026-10-30 UTC. Private media02 BIN SHA256 `76094dbf294974149583cda18744c92591f6d52e3bc5bf55ca9b559a243d662c`, CUE `39310c5398bc8c3cb7abe071d701dccd4ca6f7b5d8fe0856f051b8c1893bfb1e`. Existing DuckStation 0.1-12442, CPU100%/8 MiB previously verified in same installed configuration; no config changes, resume state, memory writes, RAM export, installation or upload. Cold title/options -> Sound Select No16 -> logical/archive7 -> record9, one ordinary Play.

## Playback observations

- Early paused snapshot after 5 s intentional wait plus UI latency: lpr record9, source_steps `0x4FD` (1277), bound1/busy0/fault0; trial_fault0/custom_active1; RRA errors0/failed0/unknown0, consumed0/releases0 at that early point. This passes the earlier media01 exact-100-step failure point, not the complete qualification by itself.
- Later bounded snapshot: last committed score tick `0x2224` (8740), beyond first eligible RR0 tick3935; lpr source_steps `0xA9EA`, bound1/fault0. Certified RRA consumed `0x99` (153), natural releases `0x89` (137), errors0/failed0/unknown0. Layer dropped0, stolen `0x3A`, layer fault0/unresolved0; RRD generation1/session1/bank1/fault0. This is actual bounded emulator counter evidence of RR0 onset and natural release, not proof of complete song fidelity or real hardware.
- Built-in audio-only PCM capture `RR0_ENVXfix_finite.wav`, 30.2588 s, stereo 44.1 kHz 16-bit, peak22650, 2,667,969 nonzero scalar samples; SHA256 `6ced906f188a3381f1c3709f8bc235d222a186f102fcb4ba367fa8ae44ebdfba`. Capture began after early paused snapshot/resume and ended before later snapshot; mixed output, not isolated RR0 or subjective quality acceptance. Host audio output was not assessed.

## Stop failure and evidence limits

Two ordinary Stop activations occurred. After the first, score and RR0 counters still advanced during the short wait. This does **not** establish that the first input was missed: native SoundTest Stop may be a fade with continuing score. A second activation was made; after ~3 s guest run, the paused snapshot faulted. Causality between first Stop, second Stop, fade/menu SE or other activity is not established. Do not characterize this as proof that one Stop alone fails.

- lpr record9, source_steps `0xC8C7`, ticks `0x3684`, bound0/busy0/fault1; trial_fault0/custom_active1.
- strict.failure2, failed_id `0x00000E2C` (3628), failed_generation1; base.fault1, nativefault byte0, layer.fault1/unresolved0, dropped0/stolen `0x53`.
- RRD bound1/record9/generation1/session1/bank1; seq_closed0/vab_deferred0/vab_closed0/fault1/stop_requested0/native_generation4.
- RRA consumed `0xBD` (189), natural releases `0xA6` (166), forces `0xD33`, errors `0xC7`, pinned1/failed1/unknown_force0; clock active1/reason0.
- RBG pending0/poison1/free_calls3/completed3/faults0/generation[1]4/bound1/producer_fault0.

Per fail-stop, no replay or cue-next was attempted and no clean Stop reconciliation was established. Root-cause diagnosis remains separate. No production, full65, complete release, audio-quality, WCET, or physical-hardware acceptance is claimed.

Candidate closed without saving. Previously hash-verified unchanged family baseline BIN `21b7c66f71b9e14209a3e9b5470e3c617230f3bcaad31d51d5ff3a17d91744f7`, CUE `93ffbccc18c1b181e12f56a73670028fc00f4083f2db87c2f889bbefad83e032` cold-booted to native title, then closed without saving; DuckStation exited and no DuckStation windows remained. GUI ownership released.
