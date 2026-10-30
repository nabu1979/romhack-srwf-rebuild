# Finite family playback evidence

Verified 2026-10-30 using official DuckStation 0.1-12442, 8 MiB / 100% CPU, unchanged technical pack (370688 bytes). These are internal technical cue substitutions, not formal song mapping or whole-F audio acceptance.

| Record | SoundSelect | Finalized WAV seconds | Own quality / fault / trial fault | Session | Observed loops |
|---|---:|---:|---|---:|---:|
|7|18|90.208|7 / 0 / 0|1|Only early zero observation; no loop claim|
|8|19|244.745|7 / 0 / 0|3|2|
|9|20|120.450|7 / 0 / 0|4|1|
|14|17|151.662|15 / 0 / 0|6|2|
|61|24|766.968|7 / 0 / 0|8|Nonloop; no loop claim|

Each correct-route identity was checked through bounded own diagnostics. Ordinary UI Stop/Play and cue changes worked. Record61 capture became longer than intended during an agent interruption; use its first100s for finite alignment and tail analysis. Its final active=1 is not itself proof of successful nonloop completion; the bounded audio tail evidence below is separate. Finalization metadata and hashes are in build-01/*.metadata.json; raw WAVs stay private.

Record14 still has the known high-frequency LFO alias defect; fault0 does not qualify its sound. Record9 mixed audio does not prove physical 735/1470-sample KOFF timing. Source-reference feature comparisons are diagnostic, not perceptual or voice-isolation acceptance. Parent completed record61 bounded100s comparison: global shift20.3s, envelope correlation0.9800226, chroma cosine0.9377734,20 feature windows; bounded tail check found capture76.3–100s (source56–79.7s after the20.3s shift) at peak1 PCM LSB and RMS approximately0.707 LSB, not exact zero. The action history contains no Stop/replay/cue change/emulator pause/seek after the sole restart through these first100 audio seconds; the next GUI operation was capture-stop at00:46UTC. This supports a natural near-silent tail, not manual-stop silence, but does not prove hardware ENDX or exact physical voice release. Record14 comparison: shift22.04s, envelope0.9719096, chroma0.8622534,3 windows; known alias remains.

## Correct SoundSelect routes and list limit

Original table analysis established No17→logical/archive17→technicalSS14 and No24→logical/archive18→technicalSS61. Earlier No21 capture was invalid (native archive13), preserved as invalid-No21-not-record14.wav and excluded from comparisons.

Actual normal UI reached No53「レクイエム」. Two further Next activations remained No53: this list clamps at53, not a wrap. This supports the original53-entry table and means all-music SoundTest coverage must not be assumed from simply replacing archive music. Exact static mapping is in ../soundselect-static-analysis-20261030.md.

## Final state

At00:48UTC, capture was off, ordinary game Stop issued, CPU debugger closed, and DuckStation exited using Confirm Exit with Save State For Resume unchecked. Subsequent window inventory contained no DuckStation window. GUI ownership released to parent. No RAM export, save state, memory edit, external upload or repository write was performed by this child.

## Evidence candidates for parent review

Source-only / text candidates: this report; build-01/gui-observations.json; correct record8/9/14/61 metadata JSON; ../soundselect-static-analysis-20261030.md; reference-audio comparison JSON and analysis scripts after parent review. Do not publish raw captures, original game assets, technical media, invalid capture, or verbose WORKING_STATUS.md as a deliverable.
