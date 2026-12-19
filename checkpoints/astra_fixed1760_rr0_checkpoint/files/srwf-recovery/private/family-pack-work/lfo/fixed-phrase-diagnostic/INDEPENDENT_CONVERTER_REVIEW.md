# Independent converter-only prototype review

2026-10-30 03:01 UTC. **GO for the reviewed in-memory prototype only.** Not
media, GUI, production, bank-allocation, waveform-fidelity or audio-quality GO.
This note covers the existing pitch-2048/22.05-kHz prototype. A different pitch
or resampler requires its own changed-output identity/tests; the later arithmetic
screen does not silently approve changed bytes.

## Exact source reviewed

| File | SHA256 |
|---|---|
| route_plan.py | `485a3113443b6d4a4647abd44d93ca859cd1c693b26a0abb2d4ae2f0166ec852` |
| vab_stage.py | `b8a801e4ddb702cdb961f38bac950a80f49f6b243fed9773c9f2decd89ffe57a` |
| derive_profile.py, corrected | `c9dbdb6f5dd8e830b92374437ae8bfa497eceea1c2b78b91b8bd09846f87de34` |
| test_route_plan.py | `1b8ba6c82099ba74d48ee66da4390e0d9e15cc9fc006a9b0f58a72f9cb4d055e` |
| test_converter_only.py | `340c65ae4622f8e918d845a24a225b8f73b2a38e17170f194ea34b3484bac7fe` |
| test_vab_stage.py | `1485a157d6e39c6eada82d59cc1f309c09901359d2f8a7ade3286fd1c682d180` |
| test_derive_profile.py, corrected | `c124f592e341876aeabbdf8bdcc31ae30c1d86a7727877c9215afb3c1709e1ff` |

One concrete provenance defect was found in the first derive_assets version:
any 32-byte ID, including the unchanged canonical catalog ID, was accepted.
The corrected hash above parses the authenticated original ID and rejects
equality. The new regression and an independent manual equal-ID check pass.
Do not treat the earlier source hash as approved.

## Independent evidence

- All 20 route/converter/VAB/profile groups passed independently after the fix
  (1.488 seconds). Compilation tests use existing C validators in temporary
  directories; they are not MIPS/native execution or actual sample playback.
- Additional compiled-C checks replayed logical controls first -> steady x3
  with retained channel state: all selected onsets pass the zero-bend/fixed-key
  metadata guard, all 189 channel-12 bends per traversal remain neutral, and
  selected values retain pitch2048. This is control-state carry, not a real
  common-player/scheduler resumed-loop test.
- Original versus lowered oscillator advancement matched for all 256 counters
  at each timer history 0/1/128/65535 (1,024 cases). Frequency31 and reset=false
  are preserved; depth changes do not change slfo_advance's period arithmetic.
- Actual generated A/B/C ADPCM lengths/hashes were checked against their current
  manifest and staged in memory only. Every header has legal predictor/shift;
  old VB prefix, old tone records, existing program records and unaffected sample
  size-table entries remain exact. Result: VH 12,832 bytes, VB 266,576 bytes,
  20 programs / 23 tones / 20 samples; VH SHA256
  `b4320bf2704c5e61f5974cc994e838673cb32eb772ed159b15be8f11a33dbc7d`,
  VB SHA256 `d78ee5101d25ec276dc3ff12d23e7c7d6694752bb3dd086f14b16fc01061e65d`.
  This is structural staging, not validation of source rendering, filtering,
  Gaussian output, source phase or listening. No staged bank was saved by reviewer.

## Semantic review

The authenticated current plans/streams prove channel12 is exclusive to all three
selected notes, with no silent/other note on that channel. First/steady note and
post-gate control contexts match; conservative tail windows do not overlap the
next note or steady wrap. Rewriting all 189 bends to neutral64 is therefore a
converter-only alternative to new runtime pitch suppression. Timing, event order,
program/CC/gain/pan controls and every unrelated wire byte remain unchanged.

New regions/samples/native programs17..19 are consistent with the actual 17
native programs, distinct from the profile's 15 source programs. Key78, source
program11, velocity, gain/pan and ADSR keyfits are retained. Region14..16 positions
are preserved. Native maps expose only channel12 for the appended programs.
Old region13/tone/sample remains intact and unused by the rewritten note records.

Metadata ratio128/181 is an explicit fixed-output representation mapping to
2048 for neutral source step11584, not the original sample's840/839 resampler
ratio. Lowered depths0 with original frequency/wave/reset satisfy the existing
fixed-source guard; nonzero bend/wrong key still fail. There is no reason to
relax that guard. The retained old region13 still causes the existing fast-LFO
quality warning; do not silently clear it or claim approximation acceptance.

The pure helpers are not general independent validators of arbitrary caller-built
plans or untrusted phrase bytes. Integration must use the authenticated load
result and verify complete route/stream/profile/metadata/native-map/VAB association
and exact generated input identities. A successful C compilation is not that
whole-chain association proof.

## Remaining gates before any actual diagnostic

1. Existing linked common-player/bridge execution with these exact derived data:
   initial start, first -> steady and repeated steady, all controls, live/tail
   metadata preflight/refresh and normal stop/close. Confirm one returned native
   voice and all three native programs select the intended one sample/tone.
2. Pause/resume, forced stop, steals/ABA, late KOFF, sample-end and VAB lifetime;
   finite nominal waveform extent is not an unconditional timing/release proof.
3. Independent source-oracle/render/filter/ADPCM/Gaussian and listening review.
   Chosen phase, nominal timing and bandwidth remain explicit approximations.
4. Distinct derived identity, final current-source/output hashes and capacity/
   readback checks. The pitch-2048 bank exceeds original No17's sample budget;
   [the capacity audit](../FIXED3_DESIGN_AUDIT.md) and later budget-rate screen
   must be resolved rather than assuming this prototype has production headroom.

No original/frozen input, runtime source, media or GUI state was changed by this
review. No unaffected all-65 replay was repeated or implied.
