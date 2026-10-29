# Record32 new bus4 diagnostic pair — local technical-cue test

This is a newly named EON/dry diagnostic, **not** recovery of the accepted old-v5
asset policy, not canonical admission and not musical equivalence acceptance.
Canonical full65 remains 51 admitted / 14 refused; record10 live bus2 still refuses.

## Exact scope and policy

Only technical PS archive entry14 is replaced with SS record32. This does not
establish a formal song correspondence. All other79 archive payloads are verified
byte-identical, including empty records. No second technical cue was required.

The two policies are `live_bus4_binary_native_eon_diagnostic_v1` and
`live_bus4_dry_control_diagnostic_v1`. They differ **only** at bank VH offset4641,
04 versus00: source region7/program4, reachable region6/native program5.
The source PCM/VB, score, tempo, pitch, EG, gain and LFO are unchanged.
Independent bus4 DSP transfer/returns, IMXL/send gains and state/timing are lost.
Existing native global FX profile, depth/work RAM are unchanged; no SE dry forcing.
The dry control is not an all-dry song.

## Build and evidence

- `../build_compact32_diagnostic.py` requires the explicit build switch
  `--diagnostic-admit-record32`. Generated assets additionally require the C
  compile-time macro `SRWF_DIAGNOSTIC_ADMIT_RECORD32=1`; it is passed only to
  assets.c, never to any generic production object.
- `../compact32-diagnostic-guarded-rebuild` is a clean guarded rebuild. All objects,
  ELF and FCORE exactly match the first build (`guarded-rebuild-proof.json`).
- All31 generic objects exactly equal full65 `../build-01`, verified inside the
  builder and independently in `test_pair_binding.py`.
- FCORE template is149504B, SHA256
  `ccd5cd94017fc930cc35c89bade2bc41816f216301c71d68520c6d53ba1dc5f9`.
- Only generated admission datum32 changes relative to the canonical table;
  no generic source/table/checkpoint is edited.
- The core, ELF, descriptors, bound core, complete640B index and loader are identical
  between policies. Identical bank lengths mean the index/core CRC/wrapper/root do
  **not** change between EON and dry. BGM differs by exactly one byte; raw media by
  exactly37 bytes in sector3126 (that byte and its EDC/ECC).
- Both generated images fit within the original owned BGM extent, with2 sectors
  spare. Resident4MiB cap, counted32KiB chunks,640B index, ISO ownership, EDC/ECC,
  CDDA and final gap protections are retained. Failure policy remains repacked-stop.

## Local media paths

- `../compact32-eon-diagnostic/SRWF_compact32-eon-diagnostic_technical.cue`
- `../compact32-dry-diagnostic/SRWF_compact32-dry-diagnostic_technical.cue`

Each BIN is536406528B. SHA256:

- EON: `4b5d7f03ef1052d1f7fdcdac4962b7bf492ad1d060ec44e84e5a5fbb072b06e7`
- dry: `4e3ccf825b0ec74eb99a631db59f432887273e33749ef94780c4d91a619061fb`

Each prepare_media authenticates the complete original image and cue, validates
all changed sectors and independent ISO ownership, then rereads the entire saved
output sector-for-sector. `test_pair_binding.py` additionally compares every raw
sector across the pair and rechecks original unselected archive payloads.

Each variant's final-loader report has19 cases using exact final wrapper/core and
actual copy-loop instructions. BIOS I/O, CRC and init calls are explicit stubs,
not hardware claims. Actual linked init separately passes9,586,975 MIPS-I model
instructions (`native-instruction-boot.json`).

The lifecycle test uses synthetic VAB/contexts and real linked/native instructions,
not sound output. An initial borrowed record31 assumption expected KeyOn by10
callbacks; record32's first note is score tick480, so no KeyOn then is expected.
The preserved initial failure log records that assumption. Revised record32 test
checks30 callbacks (nominal0.5s), then fade/pause/resume/unsupported-flag/Stop/Close.
Native emulator and audio evidence belongs to the exclusive GUI owner, separately.

No GUI access, software installation, input edits, external uploads or raw-RAM
exports were performed. Generated scores/VHs/PCM/core/media remain private;
SOURCE_EVIDENCE_MANIFEST is a positive source/test/provenance-only selection.
