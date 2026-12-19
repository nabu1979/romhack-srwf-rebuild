# SS14 fixed1760 uninterrupted capture — read-only comparison

**Decision: needs one bounded physical KeyOn-identity diagnostic, then focused audio comparison. Do not adopt or architecturally reject1760 on this mixed capture.**

## What is established

- Exact new WAV SHA256 `7a76b8aa9496016131455e6b4f04cd009a706781258ee84c16790468e4889f8b` matched; stereo signed16/44100Hz,3297695 frames/74.777664s. Source SS14 WAV `c86040ad1b218d5537d61e21952d5d1c533348c0508334be8e92ee0636abc887` and old alias WAV `baf66e06edd924c6b607191f90270510c8e4d5addc829de711699b929398dc9b` also match saved reports.
- The existing whole40s source protocol was rerun: a **single19.64s new offset** was selected and frozen; old22.04s was reproduced exactly. Every window below uses those offsets. No window realignment, timewarp, musical gain normalization or listening occurred. Analytical cosines are dimensionless statistics, not rescaled audio.
- New capture is silent0–9s, contains a brief transient during9s, silent10–19s, and sustained score audio from20s. GUI owner's ~9s screenshot elapsed is not a precise Play/audio-onset timestamp. This does not prove a10s guest loading delay.
- Original BGM/driver hashes match source-reference contract and frozen source manifest. Frozen source manifest `9f758d63…` binds new manifest `0b3fe301…` to intended candidate `a641ad30…`. Every new per-phrase file hash matched. Linked bank242464 bytes SHA `e69cfec70d4daaf159cda43df7e6c50e4fa66622dc099ed18e354a625dd303a2` equals unchanged95088-byte prefix plus exact A/B/C ADPCM. Intended derived programs/samples17/18/19 are thus authenticated; **actual physical KeyOn identities remain unobserved**.

## Actual old/new audio finding

Whole40s source comparison:

| Metric | Old alias | Fixed1760 |
|---|---:|---:|
| Log envelope correlation | .971910 | .966199 |
| Chroma cosine | .862253 | .866525 |
| Raw RMS | .103356 | .103393 |
| Clipping | 0 | 0 |

Affected source-defined1.92s windows (same prior coverage, not isolated voices):

| Phrase | Source seconds | New capture seconds | Source/old spectral cosine | Source/new | Old/new Welch spectrum cosine |
|---|---|---|---:|---:|---:|
| A | .752857–2.672857 | 20.392857–22.312857 | .549560 | .553234 | .999619 |
| B | 8.493220–10.413220 | 28.133220–30.053220 | .751906 | .745373 | .999340 |
| C | 29.378277–31.298277 | 49.018277–50.938277 | .432640 | .447142 | .997707 |

Welch8192 averages raw stereo power and is independent of instantaneous waveform phase. Old/new per-band changes within these windows are small (maximum .487dB;0–16kHz maximum .270dB). Unaffected control windows also have old/new Welch cosines .998223–.999768. **No material fast-LFO improvement is established by these mixed spectra.** This is not proof of no audible change: a quiet/masked affected voice, wrong physical route, sample/volume/ADSR issue and genuine improvement masked by the rest of the mix are not distinguished.

## Remaining differences / what cannot yet be called damaging

- New/source raw band levels remain 1.55–4.53dB lower below3kHz,4.7–5.5dB lower at3–8kHz,7.45–8.10dB lower at8–16kHz,10.63–21.91dB lower at16–22.05kHz in these mixed windows, essentially the same overall deficits as the old capture. These are **not** isolated1760-voice transfer measurements; source mixer/DSP and native mixer/reverb differ.
- The candidate deliberately limits affected-waveform passband to7.6kHz, cutoff8.5kHz, stopband9.4kHz and stored Nyquist9.474609kHz. It cannot preserve all source bandwidth. Generator unaligned raw-source reconstruction SNR is A6.99/B11.80/C20.55dB before native Gaussian; Gaussian-vs-raw0.48/1.55/2.07dB also includes documented key-on/interpolation phase/delay, so these figures must not be called audibility scores.
- Fixed phase0/timer1 is chosen at each phrase onset; source LFO is free-running without reset. Native ADSR/gain are separate approximations. This recording does not isolate ADSR/release, establish source phase equivalence, or prove that remaining differences are harmless/damaging to a listener.
- The intended waveform model contains the172.265625Hz oscillator instead of the60Hz-held alias mechanism. That architectural property is not proof that the capture actually used the intended samples or that quality improves.

## Smallest next gate

Observe A's **actual native KeyOn** near score+.650s: selected No17/SS14 and exact candidate binding, derived program/sample17, expected appended bank start address, maintained SPU pitch1760, nonzero voice volume/ADSR and owned KeyOff/release. If A routes incorrectly, stop quality inference and diagnose the route. If A passes, check B18 near+8.415s and C19 near+29.353s. Only after identity passes compare exact source/old/new affected A/B/C at original absolute gain and one fixed offset. Stop when all three intended routes are evidenced and that bounded quality comparison yields accept/reject, or when a concrete routing fault/user listening judgment is required. No broad new architecture experiment is justified yet.

No GUI, installs, external publication, original/repository writes or claimed subjective listening. Scripts and scalar/hash reports are only under `/tmp/fixed1760-audio-review`.
