# RR0 record9 normal SoundTest admission: failed diagnostic

2026-10-30 UTC. One private, finite normal-flow trial, not a production acceptance test. Candidate BIN SHA256 `8180cce7e85e1ded577e0b0bf3bbaa460434d1a3c95fe305d3a11344756be71b`; CUE `247dab2f84574765b33bf6fb905f794bf547bdc7dd22b6571e1461c49fb2d77b`. DuckStation 0.1-12442 console settings showed 8 MiB enabled, CPU clock control disabled, 100%, recompiler; no state loaded. Normal cold title -> options -> Sound Select displayed No16 (technical route logical/archive7 -> SS9). Pressed ordinary Play once. Paused after a 6-second intentional wait plus UI/tool latency; exact Play-to-pause wall time is not known, so this is not a precisely timed <=10-second snapshot.

Read-only on-screen scalars from `counter-addresses.json`, one paused snapshot:

- `lpr.record=9`, `ticks=0x698E`, `source_steps=0x64`, initialized1, bound0, busy0, fault1.
- `trial_fault=0`, `custom_active=1`, `session=1`.
- `rrd`: bound1, record9, generation1, session1, bank1, service_calls `0x35C`, seq_closed0, vab_deferred0, vab_closed0, fault1, stop_requested0, native_generation5.
- `rra`: polls10, consumed0, natural releases0, forces5, errors `0x20`, pinned1, failed1, unknown_force0. Force includes ordinary non-RR0 native stops; it is not by itself a fault diagnosis.
- Clock run ID `0x26103001`, reason0, active1, attempted1.
- `rbg`: pending0, poison mask1, flush serial `0x690E`, polls `0xD5C6`, free calls5, completed5, faults0; generation[0]=1, generation[1]=5; bound1, producer fault0.

This is a primary admission/runtime failure, not proof of music playback: record9 was selected, but the player was unbound and faulted, and the RR0 sidecar was failed with error `0x20` and no certified consumption or natural releases. `rrd.bound=1` is a distinct diagnostic field and does not override `lpr.bound=0`. Root-cause interpretation is pending. Because the fail-stop condition was met, no repeat Play, alternate route, physical KeyOn stepping, long recording, or cue-next test was performed; no audio quality or complete release behavior is claimed. No raw RAM export, memory writes, savestate, upload, installation, or repo asset changes.

Ordinary in-game Stop was sent, then candidate closed via Close Game Without Saving. Additional requested strict/layer/emission counters arrived after closure and were not read; no reopening. Unchanged baseline `build-01/SRWF_family_7_8_9_14_61_technical` BIN SHA256 `21b7c66f71b9e14209a3e9b5470e3c617230f3bcaad31d51d5ff3a17d91744f7`, CUE `93ffbccc18c1b181e12f56a73670028fc00f4083f2db87c2f889bbefad83e032` was reverified, cold-booted to native title, closed without saving, and DuckStation exited with no remaining DuckStation windows. GUI ownership released.

Auto-review initially rejected the candidate boot click based on a software-execution restriction from a separate automation. On materially clarified scoped authorization, one retry of the known-not-executed action succeeded; there was no indirect workaround.
