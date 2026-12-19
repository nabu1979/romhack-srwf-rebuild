# Record10 conditional DSP2 diagnostic — GUI handoff

**Do not start until root explicitly transfers GUI ownership.** Private local
technical test only, not user audition, formal cue mapping or adoption. Both
media use the authenticated original, standard DuckStation 8MiB/100% profile,
and the already verified SoundSelect No18 → PS archive14 technical route → SS
registration10. Four other family test replacements remain PS15→8, PS16→9,
PS17→14, PS18→61; the other 79 archive payloads equal the prior family pack.

- Matrix: `media-matrix-v2/SRWF_DSP2_matrix_diagnostic.cue`; BIN SHA256
  `dc4566d17bbd74b208c40106f576d352b2cd3f644bb75b792969cfcacf7647b9`.
- Dry control: `media-dry-v1/SRWF_DSP2_dry_diagnostic.cue`; BIN SHA256
  `3eacaac41b9f5afa2330a9fdd96eef2338a7970a7b0d340af8f182faa4c3b2c9`.
- Both have exact same record10 VH `1e08b546ac4c2432bcc2c3e539e2a72b1a1ba403529ac75ae76e0fe6a2f0817f`
  and VB `e220d96cbbfc058d54abb5058fb601c78a6ecdaf7599f1ea49f4f37eb901128f`
  (106800 bytes), score, samples and pre-existing bus1 policy. Matrix selects
  policy3 and the checked effect sidecar; dry control selects the existing
  policy2 without it. Each has passed exact original-sector/loader preimage and
  full saved-sector reread, original unrelated files/CDDA preservation, selected
  on-disc marker/VH/VB readback, and 19-case synthetic loader instruction model.
  These are not boot/audio claims.

## Minimal capture protocol

1. Verify GUI ownership, actual correct 8MiB/100% native settings and media
   identity. Use the existing documented SoundSelect navigation (WASD stick,
   L circle / K cross) and select **No18**. Start an audio-only capture *before*
   pressing Play, log explicit capture-start and play/stop times and keep >=20s
   of continuous actual music in each mode. Use identical controls/master and
   no volume normalization or fitted shifts. Stop and finalize the matrix WAV,
   close its game cleanly, then repeat with the dry media. Preserve each capture
   locally; do not send a new user demo.
2. Read only bounded state owned by this diagnostic resident; no raw RAM dump.
   The following inspected symbols have the same addresses in both exact ELFs. `status` = `0x802696d0`: u32 ticks at
   +0, source_steps +4, at_sample +8, source_fraction +12, budget +16, **record**
   +20 (must be 10), quality_flags +24, initialized/bound/busy/fault bytes
   +28/+29/+30/+31. `trial_fault` u32 = `0x8026c854`; `custom_active` u32 =
   `0x8026c858`. During playback, initialized=1, bound=1, fault=0,
   trial_fault=0, custom_active=1 and ticks/source_steps progress. Quality flags
   retain their existing warnings, not a fidelity pass.
3. Resident `storage` = `0x80264a58`, ticket policy u32 at `0x80264a70`: matrix 3, dry 2; both published ticket pointer `0x80264a50` and lpr ticket pointer `0x8026c468` should equal `0x80264a58`. `player` = `0x80269ab8`. Cross-compiled ABI offsets give bridge.effect at
   `0x8026ade4`: matrix must equal `record_effect` **0x802146f4**, dry must be
   **0**. `clock.loops` = `0x80269dbc`; 20s is shorter than a ~71.23s loop, so
   progress rather than loop completion is expected. Inspect before and after
   stop; stale/restart failure or unexpected pointer is a stop condition.
4. Exercise ordinary SoundSelect Stop/restart and a switch back to a verified
   unaffected family cue, and the existing normal SE/voice coexistence gates
   when safely available. SoundSelect Stop queues an original fade: verify
   actual context/master volume reaches zero and audible decay/silence; bound
   score time may continue. Explicit native Stop/unbind is a separate gate. Do not infer physical tail idle or VAB unload safety from logical
   cancellation. No new IRQ or extra global Flush.

## Comparison and expected windows

Original-driver reference pair is already captured and pinned under
`../reference/{full,return2-muted}/audio.wav` with 20 seconds after common
45423-frame preroll; both passed 614 positive mixer/DSP barriers. Compare the
full/return2-muted source pair and matrix/dry target pair in the same **predeclared
song-relative windows**: first 0–2s covers paired regions16/17 (nominal onset
0.048387s); 8–12s covers region11 (first nominal onset 8.343532s); whole first
20s is supplementary. All three regions are inside the existing reference; no
extension needed for those onsets. Record actual timestamps/trigger alignment and its uncertainty
once and use the same timing method across each pair, without timewarp, optimized
shift fitting, or gain normalization. Report clipping/silence, effect deltas,
channel balance, fault/progress, and audible residuals separately; do not treat
finite waveform observations as a proof of bounded source DSP linearity.

Caveat: source WAV output is scaled by 27/32 and can hide earlier SCSP clipping;
a separate 20s register replay has 1607 clipped output channels, but is not
fully PCM-identical to the original-driver reference. The full-minus-muted
pair is not an exact extracted wet stem where source mixing clips. Target EG,
interpolation, source DSP integer floors and one-sample wet latency remain
approximations. Original 44100Hz SCSP/EG score-time endpoint contract and absence
of external DSP2/SFX injection remain conditional; a local successful recording
will not establish target physical timing or whole-game acceptance.

## Additional pre-GUI checks

The exact saved matrix and dry FCORE+wrapper have each passed the existing
unaccelerated 19-case loader instruction fault matrix; BIOS I/O, CRC and native
init were stubbed there. Actual linked native-init execution also passed in the existing synthetic MIPS-I
VM using each exact saved/bound resident: matrix 74,356,815 instructions and
dry 74,353,125, return 1 with no load hazards. Reports are
`native-init-{matrix,dry}-v1/report.json`. Both remain synthetic, not
DuckStation boot or listening results. GUI transfer remains root's decision.

The complete saved matrix/dry BIN pair has additionally been compared sector
by sector: differences are confined to 5 resident sectors and 2 loader-wrapper
sectors; the full BGM archive, score, VH/VB, all remaining sectors and CDDA are
byte-identical. Report: `pair-sector-comparison.json`.

Host-only pair control: each selected policy completed first+steady with both
callback modes under ASan/UBSan and the fake allocator; event/native-onset hashes
and counts are identical (3952 onsets, 72782 source steps), while numerical
value hashes differ as intended. This is not a substitute for listening or
actual SPU output.
