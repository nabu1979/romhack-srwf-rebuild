# Media04 normal SoundTest lifecycle — replay passed, native cue transition timed out

2026-10-30 UTC. Private media04 BIN SHA256 `a497ac167609702f5d354978a33beaeb863c834104b57e1d3d5e0d2a52f9fba4`, CUE `4093f9d16043cdaf0181523eabfe550d9111cafb821a6e4c0c306c4320f1d052`. Existing DuckStation 0.1-12442, unchanged previously verified CPU100%/8 MiB configuration; no state loaded. Cold title/options -> Sound Select No16 -> archive7 -> record9; no attract demo observed before this menu. No memory writes, RAM exports, savestates, installs, uploads or repo asset changes.

## Initial play and one Stop

One ordinary Play; early 5 s requested guest wait snapshot: record9, bound1/busy0/fault0, source_steps `0x1B2` (434). After ~30 s requested guest continuation, RRA certified consumed `0x3D` (61), natural releases `0x35` (53), errors0/failed0/unknown0. Initial RRD selected generation1/session1/bank1. MAIN baseline frames `0x2DF9`, pending0, ready0, busy skips0, closed0/unpinned0, blocked `0x33`.

Own context pointer `0x80145DF0`; pre-Stop volumes +0x5C/+0x5E=`0x7F`/`0x7F`. One square Stop activation; after ~8 s requested guest run, native BGM state `0x81`, context volumes0/0, flags +0x98=`0x20` (expected retained native flag), RRA errors0/failed0/unknown0. Continuing source and pins during native fade are expected; no repeat Stop.

## Same-cue re-Play passed

One No16 Play, no manual retry. After ~12 s requested guest run: selected generation2/session2 (was1/1), bank1 reused; RRD fault0. MAIN frames `0x31BE`, pending `0x38`, ready1, busy skips0, closed1/unpinned1 (both rose from0), blocked `0x4E`. Record9 bound1/fault0; source_steps `0x63AC` -> `0x67A7` (+1019) after a further 2 s requested guest run. RRA errors0/failed0/unknown0. This demonstrates this bounded same-cue old-bank retirement and new-bind progression, not general lifecycle or quality acceptance.

## No17 original-cue transition did not pass

One Next selected displayed No17, then one ordinary Play; no retry. After ~15 s, custom_active1; native queue count3/load stage1/state `0x81`. After another10 s, native state `0x80`; after another4 s, MAIN frames `0x3E43`, pending `0x455`, ready1, busy skips0, closed1/unpinned1, blocked `0x25C` (earlier at ~25 s frames `0x3D51`, pending `0x271`, blocked `0x16A`). Thus service/blocked counts continued, but no second owned retirement was observed. At final snapshot RRD still record9/generation2/session2/bank1, seq_closed1/vab_deferred1/vab_closed0/fault0/stop_requested1. LPR historical record9, source_steps `0xEB01`, bound0/fault0. RRA dirty mask0, errors0/failed0/unknown0, RRA pin1; selected pin1. Generic pending0; native allocator-busy scalar `0x8012D010=1` (native free-ready value). One additional OWN slot0 scalar at `0x80235408` was `0x00010000`: tracked0/force_pending0/koff_consumed1; remaining slots were not inspected. The No17 native dispatch/progress, old pin reconciliation and audio were not established in this finite window. This is a retained-owned-close/queued native-cue timeout, not proof of safe free or a successful native cue; cause remains separate.

Built-in mixed PCM `maingate_finite.wav`: 133.339 s stereo 44.1 kHz/16-bit, peak27878, 8,510,568 nonzero scalar samples, SHA256 `eb065481ec6b101f69938e74220687ba04b70298bed3e953cb7f0f228c92c145`. It spans multiple phases and paused inspection gaps; nonzero mixed output does not prove No17 played, isolate RR0, or establish subjective quality. No real-hardware, full-song, all65, WCET or production acceptance claimed.

Candidate closed without saving. Previously hash-verified unchanged family baseline BIN `21b7c66f71b9e14209a3e9b5470e3c617230f3bcaad31d51d5ff3a17d91744f7`, CUE `93ffbccc18c1b181e12f56a73670028fc00f4083f2db87c2f889bbefad83e032` cold-booted to native title/logo and subsequent attract; closed without saving. DuckStation exited, no remaining windows; GUI ownership released.
