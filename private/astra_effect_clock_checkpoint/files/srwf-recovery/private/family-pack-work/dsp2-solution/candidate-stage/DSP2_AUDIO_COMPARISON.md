# Record10 DSP2 — private finite diagnostic comparison

Status: **captured and numerically compared, not a quality or whole-game
acceptance.** The matrix candidate has only a conditional original-source
SCSP/EG timing/control certificate; target physical clock and absence of
external DSP2 input remain unverified. Normal game SE/voice coexistence,
explicit native Stop/unbind, restart semantics and cue mapping are separate
ongoing gates. No user audition or public media is authorized by this report.

## Identity and capture

Matrix WAV SHA256 `39dbd47caf194f1ce22c92aaafcf087a7584c2aa281c9d45d9f3b31fa83bfe30`;
dry WAV SHA256 `15ae1cea68864a6551b912fd4b67a7ea40394718318d6e81cd6cea85c97042c0`.
Each came from an exact-original-disc-based local diagnostic using No18→PS14→
SS registration10 as a **technical cue**, not a formal mapping. The pair's
entire BGM archive, score, VH/VB, all unrelated sectors and CDDA are byte
identical; only resident and loader-wrapper sectors differ. Matrix selected
resident policy3 and the certified sidecar, dry selected existing policy2 and
no sidecar. Both were verified with bounded own-state observations: record10,
quality7, initialized/bound1, fault0, trial_fault0, expected policy and effect
pointer. Captures are independent runs, not phase-locked.

The original 20s source full and return2-muted pair were rendered by the same
pinned original-driver harness, source bank0 mixer and five command88 overrides;
source WAV hashes and barriers are in `../reference-pair-results.json`. Both
WAVs have the same source anchor. No sample, score, gain or tempo was rewritten.

## One fixed onset anchor; no fitted alignment

Each target WAV begins with a decaying UI/pre-play sound. After a quiet lead,
the first sample exceeding absolute 64 PCM units is at matrix frame173384
(3.93161s) and dry frame172561 (3.91295s). Source full's first >64 occurs at
frame2876 (0.06522s). We identify the low-frequency musical onset and map both
target onset frames to that one source frame, yielding target capture anchors
170508 and169685. These are one documented onset-based offset per recording,
not optimized cross-correlation or per-window fitting. Different threshold
crossings/latency can add uncertainty; neither the original source's nominal
score onset0.048387s nor GUI Play timestamp is claimed sample-exact. No gain
normalization, timewarp or per-window adjustment was used.

Windows are source-song-relative 0–2s (paired regions16/17), 8–12s (region11;
nominal first onset8.343532s), and 0–20s supplementary. RMS is on raw stereo
16-bit capture units, not dB-normalized. Detailed fixed-window results:
`comparison-onset-v1/comparison.json`.

| Window | Source full RMS | Source return2-muted RMS | Matrix RMS | Dry RMS |
|---|---:|---:|---:|---:|
| 0–2s | 7175.68 | 7005.75 | 5131.67 | 4970.18 |
| 8–12s | 7853.71 | 7844.36 | 5214.01 | 5224.90 |
| 0–20s | 7216.82 | 7195.28 | 4875.61 | 4856.33 |

The source pair's raw difference RMS is1525.75 /375.83 /556.99 for those
windows. The independently captured target pair's difference RMS is much
larger (7203.78 /7448.03 /6868.49); separate slot-oscillator phase, trigger
latency, interference and timing make it **not an isolated DSP2 stem** and
not a measure of wet fidelity. No target WAV rails occurred in those windows.
The source WAV is scaled27/32; no WAV rail does not exclude earlier SCSP
clipping. A separate 20s register replay has1607 clipped output channels but
is not fully PCM-identical to the original-driver reference. The source
full-minus-muted pair is not an exact stem where source mixing clips.

A phase-insensitive, raw Parseval band RMS check gives a directional but not
causal signal: in 0–2s, source full/muted 500–2000Hz is458/257 and target
matrix/dry is290/187. In 8–12s, the same band is source904/872, target366/319;
2–8kHz is source1016/971, target523/481. These are mixed signal energies from
separate playback systems; they neither establish exact SCSP equivalence nor
prove differences arise solely from DSP2. Full details and method are in
`comparison-onset-v1/band-energy.json`. No claim of perceptual listening
approval follows from these numbers.

## SoundSelect Stop observation

In the dry recording, ordinary Stop was sent at approximately capture51.5s;
1-second RMS decreased to1416 at52s,73 at53s,4.16 at54s and0.93 at55s;
all PCM samples from56–92s are zero. Bounded state after Stop retained
record10/bound1/fault0; this is compatible with original SoundSelect's fade
behavior and continued score clock, not proof of immediate logical unbind or
physical voice retirement. Play later resumed with master L/R88/88 and fault0;
a zero-master snapshot before replay and proof of score restart were not
captured. Subsequent next-cue/baseline restoration results are operator-owned.

The locked first score plan contains 261 note-layer events at nominal score
52–60s and 336 at60–70s. Continuous `source_steps` plus the zero output tail
therefore supports a UI fade-to-zero rather than a nominal score rest, subject
to the target clock and capture timing caveats above. It still does not prove
native physical release completion or successful explicit Stop/unbind.

A separate **descriptive**, phase-insensitive 100ms RMS-envelope Pearson
correlation uses the same fixed anchors. Correlation is scale-invariant but no
samples were gain-adjusted. Against the **same source-full reference**, matrix
vs dry correlations are 0.956 vs0.943 (0–2s), 0.715 vs0.881 (8–12s), and
0.808 vs0.901 (0–20s). Against the source-muted control, matrix vs dry are
0.948 vs0.947, 0.715 vs0.881, and 0.806 vs0.901, respectively. Keep the
potentially unfavorable 8–12s result visible rather than claiming uniform
improvement. These are not isolated DSP comparisons or perceptual verdicts:
independently initialized runs, phase/interference, source/target clock and
approximate onset anchors may influence them. Full method and all four results:
`comparison-onset-v1/envelope-shape.json`.


Operator's final baseline closure: after the dry replay and next-cue test,
unchanged baseline was booted, No17 resolved to record14 (quality15,
init/bound1, fault0) with tick/source progress; it was closed without a save
state at02:53:23 UTC and GUI ownership was released. Host monitor was
unavailable, so there was no independent subjective listening observation.
