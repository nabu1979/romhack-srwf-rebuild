# Record8 zero-LEA bounded source observation

120-second isolated original-driver reference was run using the unchanged approved SSF core and existing harness with its optional **register-write** capture. `build_reference8.py` is a local copy of the previous reference builder with only explicit accepted record choices changed from [0,37] to [8]. Original media/hash/map contracts remain enforced. `build_plan.py` was reused unchanged. No live emulator RAM export was performed: the initial image is reconstructed from verified source media and retained privately. All image/SSF/plan/CSV/WAV files are excluded from the source-only manifest.

The run exited zero in 20.524 seconds, under a 2GiB VM cap, maximum child RSS 529228KiB. `provenance.json` binds original inputs, unchanged core/harness, private outputs and release-bound helper.

## Actual register-event observations

The analyzer reconstructs SCSP slot register state and applies **global KYONEX to all slots at the end of each captured native-sample group**, respecting the core's single pending KeyExecute behavior. A plain slot control write alone is not treated as key-off. This is register-event reconstruction, not an internal EnvPhase/ENVX measurement.

Target SA = 0xB000 + 178320 = 0x36890. Six complete target gate intervals were observed, with no unclosed note:

`10716, 4661, 5430, 10119, 4570, 5271` native samples.

Maximum observed gate: 10716 / 44100 = 0.242993 seconds. At each on: PCM8, source-control0, forward loop, LSA=LEA=0, pitch0x7000 (0.25 source byte/output sample), EG0=0x001F, EG1=0x0012, EG bypass false, LFO0, MD0. No relevant parameter changes were found during any gate. Re-reading the **same existing CSV**, without new capture, also found no relevant pitch/geometry/EG/LFO/MD changes through each conservative release-bound interval; each tail reached that bound without slot replacement.

## Separate conservative calculation

The original region metadata independently decodes AR31 / D1R0 / D2R0 / RR18 / DL0 / KRS0, HOLD0 / LPSLNK0, unity84/key60. Existing `source_pitch_register` returns0x7000; existing bounded source-envelope helper independently returns **16370 release frames**. This is a worst-clock-phase conservative bound, **not an observed silence time**.

For this finite fixed-pitch observation, with one sample of gate timestamp allowance plus two bytes of interpolation guard:

`ceil((10716 + 1 + 16370) * 0.25) + 2 = 6774 bytes < 11520 bytes remaining in the verified tone container`.

Thus this observed six-note window does not require reading beyond the remaining source container under the stated release model and register conditions. It does not establish all-game CPU load, arbitrary longer gates, new bend/LFO histories, hardware-equivalent EG, or sound-quality approval. Zero LEA is a special continuing-address source mode, not silence; no invented loop or muting is introduced here. Conversion policy remains with the common-converter implementation/review stage.
