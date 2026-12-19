# Independent rate1760 link/logical-chain review

2026-10-30 03:20 UTC. **GO for these exact source, link-identity and logical
model results only.** No media, GUI, sound, allocator, physical lifetime or
quality GO. Corrected waveform/target-decoder review is separate.

## Exact identities

| Item | SHA256 / identity |
|---|---|
| build_rate1760.py | `d926638ab0217adf7c57ecf259a8409d3e52b1701f2067bdd4f75350e016fcbe` |
| route1760.py | `acad6e85597fff15a53c4a6872ee34853291f3ff3d77b647c43db08fcebf2238` |
| test_linked_host_loop1760.py | `2e3118fc659aa89717cd6aa5e67c3422d5ade8f0e7a15f69a89018b0f366a195` |
| linked-diagnostic-v1/build.json | `2805ef2147d4744e599ec046fadd3e4115ed97e5e86697d398db3d35dde11534` |
| Candidate | `a641ad30e8e3b2921a7ff84457e8a2befd5665248b272047ffd33c3908e4934e` |
| Final waveform manifest file | `0b3fe3012d8e13970b5496622790fe4fb47142d51447b63035ce38e43c59e795` |
| Resident | `5ffdbd8f1c27ec8ae9fc4c252ed25fc74ea3b8973fb69a80930d27f6744e4dfa` |
| ELF | `416a0f9ef81f540b9caf8cc9bc29d9df453b380c419157be382dc2f04abf7ef5` |

## Independently reproduced

- Recomputed route-plan and manifest identities, all builder-listed current
  dependency hashes, exact phrase/route associations and the candidate ID from
  identity_spec. The ID is distinct from the authenticated canonical family ID
  and matches the catalog bytes actually embedded in FCORE.
- Reproduced first/steady SFSC, derived profile, metadata, VAB header/body,
  assets and assembly transforms in memory; every stored link input is exact.
  Embedded score/metadata bytes at their linked symbols were also checked.
- The first 17 metadata records are unchanged; all three new records are exactly
  `(110,181,0x7d00,1760,0,84,78,SLM_FIXED_SOURCE_TRAJECTORY)`. The derived profile
  retains native ADSR/gain/pan, zero modulation depths and frequency31/reset0.
  The fixed guard remains key78/zero bend, not a weakened generalized mode.
- All 35 unrelated object files match the baseline byte-for-byte. Eighteen
  unrelated record7/8/9/61 stream/group/metadata spans remain exact after
  relocation. Only the intended assets, streams and profile14 objects differ.
- Relinked the exact existing 38 objects using the authenticated compiler in a
  temporary directory: the ELF reproduced byte-for-byte. Independent ELF
  allocated-section serialization reproduced the 370,688-byte FCORE exactly.
- Staging yields VH12,832 / VB242,464 bytes, 20 programs / 23 tones / 20 samples,
  with original sample-body prefix retained. This is geometry/identity proof,
  not native SPU allocation or coexisting-SE evidence.

## Logical execution

The ASan/UBSan host first-plus-steady repeated-step/callback differential was
independently rerun against temporary copies of the exact linked inputs. Its
entire JSON report matches the stored result: 5,939 callbacks, loop count2,
pause/resume/logical stop, 265 round-robin fake allocator steals, all three
derived onsets at least twice, every retained mapped live/tail value pitch1760,
quality flags15 retained. Event/native/value/state diagnostic hashes match
between repeated-step and callback modes. The harness hash is
`a48abdb5a1b74bd067b0499fcd9fe96b1fa059239d15797f00e511f364850c6e`.

The implementer's separately running exact-resident original-MIPS synthetic
init reached terminal PASS: result1, 59,208,450 instructions, 127.230 seconds.
That report was inspected with the exact FCORE hash; this reviewer did not
duplicate the run. BIOS/native endpoints are explicitly modeled, and init is
not score playback or an elapsed-time measurement.

## Limits retained

No native allocator or physical ADSR/sample-end/retirement is exercised by the
host fake allocator, and no real CD/SPU/Flush timing, SE/reverb coexistence,
KOFF skew, pause/close hardware lifetime or audio was established. Nominal
chosen-phase timing and ~9.475-kHz Nyquist remain explicit approximations.

This builder validates and consumes the new manifest but its link success does
not independently prove that manifest's source rendering, corrected ADPCM law,
filter or Gaussian reconstruction. Require that separate review. The older
2048 reconstruction defect and its NO GO are not silently waived by this link.
No other media payload preservation claim is made before media exists.

No original/frozen input, reviewed source, existing output, media or GUI state
was changed by this reviewer; only temporary verification outputs and this note.
