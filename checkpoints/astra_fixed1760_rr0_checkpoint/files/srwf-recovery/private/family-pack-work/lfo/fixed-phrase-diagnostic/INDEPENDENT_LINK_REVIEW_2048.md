# Existing pitch-2048 link chain: independent review

2026-10-30 03:14 UTC. **GO for the existing link identity and logical-model
chain only; NO GO for claiming its decoded/Gaussian artifacts are exact pinned-SPU
reconstruction. No media, GUI, listening or quality approval.** This review is of
the existing 2048 candidate, not a decision to use it instead of a later rate.

## Exact identities

- Builder `build_diagnostic.py`:
  `d2859a3e9731b42259cc3bf6831260436924aba6fa2e2916006b010570d3c0f8`.
- Final generator manifest file:
  `9f758d63ce63bc2158fc10379a09429608b5f9ad9fc7e0015f44b064ae0e5b43`;
  internal waveform identity:
  `b114a6299e6ba3781b3729fba9efd61eb17982ac2c1f21161b493051e8b489ce`.
- `linked-diagnostic-v1/build.json`:
  `1d90b8869937e61755ced7e8fc2101b1b28ecb5856fa9892776142b213129849`.
- Candidate ID:
  `0f8bfe42bfeeea7fdb12a5edd08598837d5787e1837a00d6c3a6e4db2ec23e1e`.
- Resident 370,688 bytes:
  `2df7bb3bd2a5e8dd50716cae2bd1a7ea6b06d35c96950f7d1e7533cb6b18f619`.
- ELF:
  `3495682e27249dabf87e15aa4ae8fc3be9fe02ef2778c2dddc6f5e20ec562805`.

## Independent identity and behavior checks

Recomputed the canonical route-plan hash and final manifest's internal identity,
checked its current listed dependencies and exact supplied route/phrase association,
and reproduced all in-memory score/profile/metadata/VAB/asset/assembly transforms.
They match the stored link inputs byte-for-byte. Recomputed candidate ID from
identity_spec matches the catalog bytes in the resident and differs from the
authenticated canonical parent. The final manifest, not historical generated-v1,
is the bound waveform input.

All 35 claimed unchanged object files match the baseline exactly; only assets,
streams and profile14 differ. Eighteen unrelated record7/8/9/61 immutable
stream/group/metadata spans were compared after relocation and remain exact.
The original linker script is retained. Independent relinking of the existing
38 objects with the authenticated compiler reproduced the exact ELF above;
independent allocated-section serialization reproduced FCORE exactly. No other
archive/media payload comparison is implied: no media was created by this review.

The exact resident passed an independent original-MIPS linked init run:
**59,208,450 instructions, result1, 125.290 seconds**, no modeled load hazard or
ABI failure. This is the established synthetic interpreter with explicit native/
BIOS boundaries, not guest elapsed time. Its new data/descriptor association was
actually traversed rather than inferred from compilation.

`test_linked_host_loop.py` SHA256
`7d2e9e27dcd338ad8c7314697fb0bc0f5fe712413c1b80918d3f2f47d2fc1f38`
was independently run against temporary copies of the exact linked source inputs.
Its complete JSON report matches the stored report: first + steady, loop count2,
pause/resume/logical stop, 265 fake allocator steals, each derived onset at least
twice, retained live/tail pitches2048, quality flags15. Callback versus repeated-step
event/native/value/state diagnostic hashes match. Native allocation, physical ADSR,
sample-end, Flush/MMIO and SE/reverb are fixtures or absent, not verified outcomes.

## Concrete target reconstruction blocker

Parallel independent review of the current final generator found that its shared
`spu_adpcm.py` decoder uses a combined rounded predictor
`(old*a + older*b + 32) >> 6`, while pinned DuckStation DecodeBlock shifts each
predictor product separately and does not add32. Literal pinned-law decoding of
the final A/B/C files differs in 49,330 / 51,435 / 62,669 padded frames, maximum
83 / 79 / 83 units, RMS10.67 / 11.23 / 12.57; first differences618 / 86 / 170.

The ADPCM is structurally valid lossy data, but saved decoded waveforms and all
downstream Gaussian metrics are **not exact pinned-core target reconstruction**.
Use a corrected private local decoder/oracle and regenerate/check diagnostics
under new identities. Do not modify the frozen shared codec merely to make this
new diagnostic pass. Do not reuse old reconstruction metrics as later-rate proof.

The raw supplied-trajectory SCSP oracle and centered lossy filter stages received
no second concrete defect finding in that review. Their scope is deliberately
pre-envelope fetch/address/PLFO under chosen phase and nominal controls, not
RunEG/TL/gain/DSP, actual driver PCM or free-running slot-phase recovery.
Gaussian indexing itself agrees with the pinned KeyOn/interpolation scheme;
the concrete error is upstream ADPCM decoding. See the independent generator
review for its exact source scope and 19 passing self-consistency tests.

Real native bank allocation/nonoverlap, full VAB lifetime, actual KOFF/pause/clock
behavior, sound and quality remain open. The 2048 sample bank is266,576 bytes,
larger than original target-cue budgets; this link GO is not permission to install it.
No source, existing output, original input, media or GUI state was changed by reviewer.
