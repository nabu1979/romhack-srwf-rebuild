# Isolated heartbeat runtime — 2026-10-28 UTC

Status: bounded title→battle→Start-cancel→title route PASS; baseline cold boot restoration verified. No production/audio-clock acceptance.

Separate `SRWF_heartbeat.cue` cold boot at approximately 23:26:47 UTC. Accepted v007/original remain untouched. No savestate loaded, RAM export or timer MODE read. Native capture is local only.

Paused scalar A: ticks 0xA5C8 (42440), native VBlank 0x149D (5277). PC 80102ABC, outside IRQ in native VSync waiting. Paused scalar B: ticks 0xE975 (59765), VBlank 0x1CB1 (7345), PC80102B04. Both snapshots enable/generation/expected=1, inflight/internal=0, attempted/configured=1. Delta ratio17325/2068=8.377659574 ticks per native VBlank. This is not a wall-clock Hz measurement; native NTSC cadence must be accounted for before declaring exact frequency. No interrupt storm was observed; native game proceeded at displayed59–60FPS.

Callback6 observed at8012DAF8=8020C1F4 (linked heartbeat). Neighbor foreign callback0/2/3 observed80103244/80105574/80103358. Native sound callback at8012EB94 remains800FA978. These observations do not certify arbitrary unseen overlay ownership.

Local capture `/workspace/shared/SRWF_heartbeat_trial.mp4`:76.900998s,640x480 video and44100Hz audio. Sampled real frames show title screen, automatic Dunbine battle animation, then Getter Dragon battle animation. Audio is non-silent. Host desktop's stale game-list image is not used as render evidence. Return and shutdown results follow below.

Capture metadata gives nominal rate598173/10000=59.8173 frames/s, rather than60. Combining this with paired RAM deltas gives501.128976 ticks/s, close to designed44100/88=501.136364 within scalar-boundary/frame-rate rounding. This corroborates expected cadence in the installed emulator, not physical hardware timing.

Second local capture route2:58.227007s, Getter completion and Gundam battle. Third capture route3: Gundam completion, Z Gundam battle, Evangelion first-unit battle. Tick snapshots continued0x15B6F then0x1FAD7 with unchanged enable/generation/configured and inflight0. First capture mean/max volume−19.3/−0.4dB; second−17.6/−0.0dB. Non-silence alone does not certify all voices or musical equivalence.

## Return and shutdown

The initial automatic attract sequence contains many consecutive battles, not one clip. Observed Dunbine, Getter Dragon, Gundam, Z Gundam, Evangelion, Mazinger Z, Ideon and Combattler V. Parent approved normal Start cancellation rather than waiting for the entire natural sequence. Verified existing Controller1 Start=Keyboard/Enter without changing bindings; sent Start once. Capture `SRWF_heartbeat_return.mp4` shows transition to the title menu (Start/Load/Continue/Option), sustained without hang. **This is not natural full-sequence completion.**

After return, ticks0x32740, enable/generation/expected/attempted/configured remain1, inflight/internal0. Callback6 remains8020C1F4; foreign0/2/3 remain80103244/80105574/80103358. Normal title return did not activate a terminal guard. Therefore terminal-stop/no-late-callback remains model-tested, not runtime-proven; frontend power-off must not be misreported as guest stop-hook execution.

Close Game Without Saving selected; application title changed to DuckStation0.1-12442 (guest powered off). Accepted `rebuild-baseline/v007/SRWF_v007.cue` then started as fresh disc, window identitySRWF_v007 confirmed. Baseline FCORE SHA0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1 and disc SHA08f1d612f09923b62d5af3730b1dd7cee7221736db3e3659a67e530786377fb9 were rechecked unchanged. No state was saved or loaded.

Baseline restore capture `SRWF_baseline_restored.mp4` explicitly shows accepted v007 title screen and subsequent automatic Getter1 battle rendering. Baseline left paused after this confirmation, no capture active. This completes the isolated route and restoration.

## Result and remaining finite gate

PASS for one cold-boot acquire, approximately501Hz RAM-only heartbeat, IRQ return/native frame progress, multiple attract battles, normal Start return to title and unchanged-baseline coldboot. No SPU/music scheduler was connected. Actual terminal release/late-callback requires a separate targeted guest lifecycle execution; current route never called it. The next useful implementation step is a bounded owned-commit candidate with explicit timing budget and safe producer/consumer handoff, not a claim that this heartbeat already improves music. Unknown gameplay/overlay writers and all-title portability remain outside this result.
