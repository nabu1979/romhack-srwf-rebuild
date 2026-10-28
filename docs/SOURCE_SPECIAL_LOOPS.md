# Special sample-loop boundaries (diagnostic, 2026-10-28)

## Evidence and scope

Pinned existing approved local Mednafen SCSP implementation:
`private/toolchain/ssfplay-a28e0d7/niekvlessert-ssfplay_tools-a28e0d7/mednafen/src/ss/scsp.inc`
SHA-256 `18cde759943a765a3466bac6724a363d4b225551e158df4200b5ff775615a243`.
The observations below describe this emulator implementation, not a new hardware
measurement. Source register assignment is at lines 399–415; key-on reset at
1486–1505; boundary correction at 1508–1550; interpolation lookup at 1565–1626;
phase advance at 1628–1630. `scsp.h` declares CurrentAddr/LSA/LEA as uint16.
No FM, shortwave addressing, envelope progression, PLFO progression or audible
quality is asserted by the isolated model.

`tools/scsp_loop_boundary.py` provides a code-only register/phase model.
`tools/verify_scsp_loop_boundary.py` extracts the actual boundary block from the
pinned private core, compiles a tiny host oracle using existing g++, and compares
20,000 deterministic state/register cases. All state and two lookup addresses,
6-bit interpolation fraction and access-enable results agree. Four asset-free
unit tests cover relevant edge boundaries. No PCM output or media is generated.

## Exact no-FM lookup rules

- Address is uint16; phase is Q14. Loop correction is done once per output sample,
  before lookup, not repeatedly until the address lies in the loop.
- Forward interpolation reads actual sample offsets `a` and uint16(`a+1`). The
  next sample is **not** replaced with LSA at LEA. Thus one guard sample beyond
  the extracted `[0, LEA)` data is required for fractional interpolation near
  LEA. RAM wrapping/masks apply only at the final physical-memory lookup.
- In reverse direction the core complements both address and phase before
  interpolation. Fraction becomes `63-fraction`, not `64-fraction`.
- Pingpong reflects the internal coordinate by subtracting `2*LEA` on its upper
  turn and adding `2*LSA` on its lower turn, toggling direction. With LSA=0,
  LEA=3, unit sample increment, lookup triplets `(a,a+1,fraction)` are
  `(0,1,0),(1,2,0),(2,3,0),(2,3,63),(1,2,63),(0,1,63)`, then repeat.
  This is not the same as blindly concatenating PCM and its reversed array.
- Nonzero LSA introduces an onset prefix; large pitch steps retain overshoot and
  receive only one correction. A generic modulo or repeated reflection is not
  equivalent for all register states.

## Original-input findings

Input BGM SHA-256:
`97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131`.
Planner region/sample identifiers are scoped to each record, not game music IDs.

### Record 8, region 17

Program 16, key range 0–60, PCM8, source-relative start 178320, LSA=LEA=0,
forward loop, unity key 84. The previously observed three affected notes are
key 60. Tone container size is 189840; 11520 bytes physically remain after SA.

**Zero LEA does not imply silence or zero-length playback.** With LSA=LEA=0,
forward correction adds zero, so the uint16 address keeps advancing and wraps
at 65536. Access is not disabled. At nominal key 60 (two octaves down), no
pitch modulation, the diagnostic increment is 4096: first lookup offset 0
is used four times, then offset 1 four times, etc. The zero-length extracted
PCM is a parser/representation limitation for this special register geometry,
not evidence that the source voice produces no sound.

A faithful bounded conversion therefore needs actual loaded sound RAM, SA,
gate/release lifetime and maximum pitch trajectory to prove the accessed span.
The 11520 remaining container bytes alone do not establish the contents of
later RAM. Do not silently mute the region or assign an invented finite loop.

### Record 61, sample 1

PCM8 start 13194, LSA=0, LEA=16329, pingpong. Tone size 29524 means exactly
16330 bytes are available from SA: the LEA guard sample exists in the source
container. Shared sample is referenced by five region definitions with different
unity keys/pan/release settings; the observed plan has 60 affected layers.
LFO frequency 25/depth 6 is a separate unresolved profile support issue.

Boundary semantics and the guard location are now reproducible without guessing.
This does **not** authorize replacing source pingpong with a forward-loop recipe:
the rendered boundary depends on phase/pitch, and PS1 interpolation/ADPCM introduces
another approximation. Any future expansion/resampling algorithm must be checked
against the address model including fractional phase and overshoot. No converter,
production profile, quality default, or existing accepted Mio output was changed.

## Reproduce

```
python -m unittest discover -s tools -p test_scsp_loop_boundary.py
python tools/verify_scsp_loop_boundary.py
```

The second command requires the already-present approved core and host compiler.
Private diagnostic result: `private/scsp_loop_boundary/result.json`.
