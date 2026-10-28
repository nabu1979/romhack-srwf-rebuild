# Unselected high-pitch conversion options

2026-10-28. Local investigation only; current converter, accepted Mio, Colab and
media are unchanged. No title is assigned to record7 without identification.

The examined first traversal uses region13/source program10/sample13 for40
notes. Four key100 notes require an ideal SPU pitch register20642.546 (5.04x),
above16383. The other36 notes must keep their original sample if a high-key
variant is eventually approved. Clamping pitch or deleting notes is not offered.

`tools/diagnose_high_pitch_options.py` evaluates explicit candidates without
selecting one. It requires the already available numpy/scipy and pinned private
input; does not install anything, write media, or publish waveform data.

| High-key-only derived sample | Additional ADPCM | Pitch error | Source spectral energy above derived Nyquist |
|---|---:|---:|---:|
|3/4 frame count|3184 bytes|+0.0101 cents|4.82%|
|1/2 frame count|2128 bytes|−0.0458 cents|8.62%|

Both linear and Kaiser5 polyphase resampling were evaluated. Anti-alias filtering
changes spectral content; linear resampling may alias. The measured reference is
linear interpolation, not the source SCSP or target SPU Gaussian interpolation,
ADSR/LFO/DSP chain. Its SNR values in the manifest are diagnostic, **not an
audible-quality ranking or acceptance**. Spectral energy above a cutoff does not
mean that percentage of audible sound is lost, especially at this high pitch.
Additional memory excludes new native tone ranges and bank staging overhead.

Pending decision, once the overall technical route is ready: accept a separately
verified high-key-only approximation (with a meaningful grouped audition), or
keep this record pending. No conversion default or quality preference has been
inferred. Lower-key preservation is an integration requirement, not claimed
validated in a new playable build. Loop/pitch edge handling for other records is
separate and cannot be decided from this one-shot result.
