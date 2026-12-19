# DSP2 paired diagnostic runtime result

Confirmed 2026-10-30 UTC. Private diagnostic only, not production mapping or user acceptance.

## Exact finite evidence

- Matrix and dry coldboots used the reviewed local images in `GUI_HANDOFF.md`, unchanged emulator CPU100%, 8MiB configuration (observed 02:22:34). SoundSelect No18 reached technical SS record10, quality7, initialized1/bound1/busy0/fault0 in both. Matrix policy3 and effect pointer `802146f4`; dry policy2 and effect0. Both published ticket pointers `80264a58`; trial_fault0/custom_active1. The separate lpr ticket pointer was not inspected.
- `matrix-native.wav`: SHA256 `39dbd47caf194f1ce22c92aaafcf087a7584c2aa281c9d45d9f3b31fa83bfe30`, 8,171,618 stereo PCM16 frames at44,100Hz. Capture request02:26:26.692, Play02:26:26.974, first debugger pause02:29:01.377, finalized02:30:34.545. The initial20s musical interval is uninterrupted; the whole185s recording must not be treated as uninterrupted. Backend identified musical onset at frame173384 after UI/preplay decay, rather than assuming the wall-clock trigger is onset.
- `dry-native.wav`: SHA256 `15ae1cea68864a6551b912fd4b67a7ea40394718318d6e81cd6cea85c97042c0`, 4,093,919 stereo PCM16 frames at44,100Hz. Capture02:40:14.079, Play02:40:14.303, ordinary UI Stop02:41:05.597, finalized02:41:46.872. No debugger pause or other playback action during this recording. Backend measured fade after Stop and exact-zero samples at capture56–92s.
- UI Stop is fade-to-zero, not immediate unbinding. Matrix bound/source advancement after two Stop inputs is therefore **not proof of Stop failure**; its post-Stop audio was not captured. Dry output fade is established. Stopped master volume was not directly read; physical retirement/native explicit Stop-unbind is not established.
- Dry ordinary replay02:44:21.107: record10/bound1/fault0 with positive master88/88. Cumulative source_steps increased; this does not prove replay reset to score start. Ordinary next-cue No19 reached record8/quality7/bound1/fault0. Dry closed without resume state02:47:07.

## Unchanged-baseline return and closure

Coldbooted unchanged `build-01/SRWF_family_7_8_9_14_61_technical.cue` around02:48:15. Normal attract battle and title/options observed. No17 Play02:51:46.837 reached record14/quality15/init1/bound1/busy0/fault0. Own status snapshots showed ticks `296A`→`2C35`, source_steps `6026`→`777A`. Closed normally with Save State For Resume unchecked; DuckStation absent from window inventory02:53:23.253. GUI ownership released.

## Limits

No independent perceptual audition; capture/numerical analysis only. No battle SE/voice coexistence test, no physical tail/VAB retirement proof, no sample-exact trigger claim, no production/full-game quality claim. Comparator owns one independently identified onset anchor and approximate fixed windows; no gain optimization, per-window fitting or time warp. Full paired comparison belongs to the backend report, not this UI evidence record. No RAM export, savestate or external media upload performed.

Detailed scalar/timing evidence: `GUI_STATUS.json`. Source/reference identities and comparison contract: `GUI_HANDOFF.md` and backend report.
