# Independent rate1760 dry repack / loader review

2026-10-30 03:26 UTC. **GO for the exact private dry bytes and code/model
chain below only.** No full media, GUI, native allocation, physical voice
lifetime, sound or quality acceptance. The prior exact link/logical review is
[INDEPENDENT_LINK_REVIEW.md](INDEPENDENT_LINK_REVIEW.md); waveform review remains
separate.

## Exact identities

| Item | SHA256 / identity |
|---|---|
| prepare_dry1760.py | `94f06bc11ee1befb2c4c6b17d3eae1a1264e3adc31d188d0aa0d0bf21f9e8aed` |
| archive.py | `46f88c40d7e541ad0c2a609d6153d2a09a84b7752444feaf8e0528f0fdef4d38` |
| loader_index.py | `0a26c8a58ba5f37705b0aebc756a48118fd1457e74fb24660a09640479a12c0f` |
| test_loader.py | `a669a90f4769e8a2be2d14ad95ccf69405850318ee65da562d2ae30b66d9fa2e` |
| linked candidate | `a641ad30e8e3b2921a7ff84457e8a2befd5665248b272047ffd33c3908e4934e` |
| resident template | `5ffdbd8f1c27ec8ae9fc4c252ed25fc74ea3b8973fb69a80930d27f6744e4dfa` |
| dry-v1/BGM.BIN | `db824687d893550325d283bcb780fc47b5caf6ac81dafd9f685204f975357897` |
| dry-v1/FCORE.bound.BIN | `2efee864d2303e096c4e99763b92aa665584c17c89f7f4c235c5be291cc44093` |
| dry-v1/SRWFMOD.EXE | `e8512b5aedd0450f0962a66be1204646c65528affd9d46f8491aac1b1486ec68` |
| dry-v1/media-preparation.json | `6693c3e7d59d20b2fc843a1916c9bc1c46a7791be1068909f603349411c9fa33` |
| dry-v1/loader-test-report.json | `d2e6fd6c185634087d632cc4ead579563524f17d123477ddfe49bf3099e07b69` |

The archive helper is
`private/astra-common-converter/all65-package/archive.py`; the two loader
sources are in `private/native-entry-reconstruction/loader/`.

## Independent checks

- Executed the exact preparation with only its output root redirected to a
  fresh temporary directory. All six output files (archive, bound core,
  wrapper, preparation report, loader report and log) reproduced byte-for-byte.
  The existing six files were hash-checked unchanged afterward. No full disc
  image or GUI operation was performed.
- Independently decoded all 80 self-relative archive spans without the archive
  helper. Compared with the 13,301,216-byte family archive, SHA256
  `63a13943c6fa1492c4819715059fe6f5f3b47e96e22cb1f136408a7b8886d53f`,
  **only entry17 payload differs**. Index offsets necessarily move after that
  larger payload; this is not a claim that every other archive byte offset
  stays fixed. All 75 unselected payloads and the empty-entry set remain exact
  against the original archive.
- The five technical routes remain PS14/15/16/17/18 to SS7/8/9/14/61. Each
  28-byte SEQ has its exact SFTR marker; each VH and VB slice equals its
  authenticated source file. Target entry17 contains VH12,832 / VB242,464 and
  the reviewed derived bank, not the old record14 bank. The linked candidate
  preserves its distinct identity and previously reviewed fixed1760,
  ratio110:181 score/profile/metadata association.
- Bound FCORE remains 370,688 bytes and differs from its exact linked template
  **only** in the zero-initialized 640-byte index reservation at offset
  `0x1275c`, now exactly the archive table. Both surrounding spans match.
- Contract regeneration and wrapper generation are exact. The existing 19
  native scalar-hook preimages plus loader-owned SetMem patch yield 20 scalar
  stores; the separately authenticated index publication contains 160 words.
  This adds no new IRQ scout, hook class, cache policy or runtime object.
- Independently reran all 19 exact loader instruction-model cases. Both initial
  IRQ-state success paths publish all 20 scalars and 160 index words after init;
  all 17 injected-failure paths publish neither. Every case reports zero
  modeled load hazards and no copy acceleration. Success is 747,772 / 747,769
  modeled instructions, 12 helper reads, wrapper code/data2,944 bytes. The full
  wrapper EXE is 38,912 bytes with staging geometry unchanged.

## Baseline safety and remaining gates

The reviewed helper refuses an existing output directory, authenticates the
original EXE and linked resident, and writes only three new private helper
files plus reports/log under its output directory. It does not modify original
inputs, family outputs, a disc, emulator state, or any SPU state. Repacked-load
failure is the explicit diagnostic stop, **not** an original-music fallback.

Its layout result is arithmetic within the original BGM extent: archive
LBA1330..7898, resident7898..8079, five sectors left before old end8084. The
call supplies `other_file_spans=[]`; consequently this dry result is **not an
independent ISO directory/overlap/CDDA preservation validation**. Any later
authorized media preparation must validate the actual original directory,
extents, unchanged sectors and output identities separately.

BIOS I/O, CRC calls and native init are explicitly stubbed in this loader
matrix. Original-instruction init was separately checked in the prior link
review, not repeated or replaced here. Neither result establishes real CD,
cache-flush, allocator/SE/reverb, ADSR/sample-end/KOFF timing, pause/close
hardware lifetime or audio quality. The chosen-phase and bandwidth
approximations remain explicit and unaccepted for production.
