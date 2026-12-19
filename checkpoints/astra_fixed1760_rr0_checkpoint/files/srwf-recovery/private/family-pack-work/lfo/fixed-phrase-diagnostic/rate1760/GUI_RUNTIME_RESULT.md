# Rate1760 finite GUI diagnostic

2026-10-30 UTC. Private technical diagnostic, not subjective quality acceptance.
The candidate BIN/CUE SHA256 were `e1bfff0c90c3478a152c587c055fe5f95e06ddb8f29c8bd6ce82a720bd6f817a` / `0c93704bb174c89b1e29e7fb3854e2659d9d3880d33872b15c104338919d4f0d`. DuckStation 0.1-12442 showed 8 MiB RAM and 100% CPU. Host cubeb failed and fell back to null output; built-in PCM capture was used.

## Paused on-screen snapshot

No17 selected and played. At first paused snapshot own status record14, quality15, initialized1, bound1, busy0, fault0; ticks `0x1AFE`, source steps `0x2D16`. Music VAB ID1 state1 start `0x173F0`, size `0x3B320`=242,464, end `0x52710`. All 16 states were `01 01 00 ... 00`. Other live bank ID0, associated with SE cache record0, had start `0x1010`, size `0x163E0`, end `0x173F0`. Other three SE record slots FFFF. Allocator pointer `0x80151350`, capacity 32, last index2; rows `{0x1010,0x163E0}`, `{0x173F0,0x3B320}`, `{0x40052710,0x2D8F0}` (final free tail). Native reverb reserve flag0 and start units F204; SPU State independently displayed reverb Base Address `0x0003C810 (F204)`, corresponding to byte start `0x79020`. Thus music is disjoint from the one observed live SE bank, all other allocated rows, and current reverb workspace. Free interval below reverb was `[0x52710,0x79020)`=0x26810; the allocator tail extends to 0x80000 and includes reverb space.

After normal Stop/Play menu inputs, own status was record14/quality15/init1/bound1/busy0/fault0, ticks `0x216C`, steps `0x5FBA`; the same two state bytes, sizes, starts, and three allocator rows were re-observed. This is finite SoundSelect behavior, not a battle/voice, arbitrary SE load, fragmentation-history, or physical release guarantee. Menu inputs produced no visibly reported SE load failure, but host playback was unavailable, so do not claim audible menu SE. Static original No17 sample-body demand is 246,688 bytes vs candidate 242,464, saving 4,224; no same-route original allocator snapshot was collected in this trial.

## Captures and transition

`runtime-media-v1/fixed1760-finite.wav`: SHA256 `67179ec83ac9f0a54bc3edb5fe4e1f1691948f1c57f8cd2c7516607ede318c65`, stereo 44.1 kHz 16-bit, 67.389s, peak 25,625, 5,444,819 nonzero scalar samples. Contains a Stop/Play during capture around 32s; it is not an uninterrupted first pass.

`runtime-media-v1/fixed1760-uninterrupted.wav`: SHA256 `7a76b8aa9496016131455e6b4f04cd009a706781258ee84c16790468e4889f8b`, stereo 44.1 kHz 16-bit, 74.778s, peak 21,452, 4,822,536 nonzero scalar samples. File-save call began 03:58:10 and returned 03:58:30; next call sent right then Play and a screenshot returned by 03:58:40 showing No17 and capture timer 00:00:09. This is a coarse upper bound elapsed at screenshot, not precise Play or audible-start time. There were no game controls or pause between Play and Stop Capture. Timer showed 51s by 03:59:22, 1:01 by 03:59:32; finalized subsequently. Nominal route metadata places A/B/C onsets at 0.650/8.415/29.353s, C nominal gate end 31.802s, source release bound through ~33.286s; coverage is conditional on actual alignment and runtime progression, not isolated voice proof. File includes capture preroll and possible preceding tail. Source-matched analysis belongs in a separate report.

Afterward No18 was selected and played; own runtime snapshot record7, quality7, initialized1/bound1/busy0/fault0, ticks `0x83A7`, source steps `0x38946`. Diagnostic game closed via Close Game Without Saving. Baseline BIN SHA `21b7c66f71b9e14209a3e9b5470e3c617230f3bcaad31d51d5ff3a17d91744f7`, CUE SHA `93ffbccc18c1b181e12f56a73670028fc00f4083f2db87c2f889bbefad83e032`; cold-booted to the native title screen; then closed through Close Game Without Saving and exited DuckStation. Window inventory contained no DuckStation windows at 04:04 UTC.

No savestate, raw RAM export/write, upload, install, or repository change. WAVs and game media remain private.

**Important negative observation:** No physical KeyOn at pitch1760 or derived sample IDs17–19 was directly observed on-screen. Record14 binding/progress and static metadata do not establish those gates actually reached hardware; SPU State was inspected outside an attributed onset.
