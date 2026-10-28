# Title trial failure and corrected CD-read contract

Confirmed 2026-10-28. v001 was silent in the user's test (Slack1793163709.576319). This was an implementation/test-contract omission, not evidence of an incorrect user RAM setting or infeasible conversion.

## Evidence

The supplied FBOOTEXE state (Slack1793163886.864649; SHA256 `305c335803ab733ce321635f381816516229deb3640d0dacb9d20859a07a25cb`) contains 8 MiB RAM. Resident bytes 0..32767 match v001 exactly; its remaining 10320 bytes are zero. All 20 hook words remain original and resident init/session/player are untouched. Title logical49 contains the intended END-only SEQ and marker.

v001 requested FCORE reads of 32768 and 10320 bytes. The latter is not a multiple of 2048. The supplied SCPH7000 BIOS CD read implementation (ROM offsets7a24..7a5c) rejects nonsector length or file offset with error22 / return -1. Its EOF handling at7b40..7b74 limits the returned byte count to remaining file length. [BIOS read contract](https://psx-spx.consoledev.net/kernelbios/#a02h-or-b34h-readfd-dst-length-read-data-from-an-open-file).

The strict read model executes the byte-matched historical wrapper and reproduces the second-read failure, zero published hooks and unpatched entry handoff. The earlier stub incorrectly accepted arbitrary byte reads; the predecessor NEW test already had this restriction. Model coverage and successful CHD hashes did not establish BIOS-contract compliance.

## Correction and acceptance

Pad the actual resident file with 1968 zero bytes to45056; request32768+12288. ISO file length, chunk/full CRC, hash, reserved end and installed bytes must all describe that same padded file. Reject nonsector contract generation. Re-extract the final CHD and validate its own wrapper/core/ISO length rather than only build inputs. Preserve v001 for comparison. The next trial uses `SRWFMOD.EXE;1` (expected derived serial `SRWFMODEXE`, runtime display not yet verified).

The 2MiB/helper-failure path restores SetMem2 and leaves original executable hooks untouched. **It does not restore the original title music:** the archive's END-only trial SEQ still exists, so that path is silent. This is a code-safety fallback, not full original audiovisual behavior. Original media remains unmodified and is the rollback option. No native sound guards are relaxed to hide this loader failure.

Even after the corrected media passes strict reads and CRC checks, actual game playback/tempo/loop, SE/voice coexistence and VAB retirement remain acceptance gates.

## v002: archive index duplicated in the executable

The next distinct state (Slack1793165564.643329, SHA256 `54ca21d8370a471aeb97c39049b083a402db38786641c63df629285e3d70f943`) confirms all20 resident hooks and resident code are installed. Initializer ran, but custom play/session never started. Thus the sector-loader correction worked; silence moved to the game's native material-loading boundary.

The runtime index pointer at80127250 points to an EXE-resident640-byte duplicate at8010ffcc. Updating BGM.BIN's table alone did not update this copy. Entry45's raw end word at80110138 remained `00ac7f3c` instead of `00aa3f78`, leaving147396 extra bytes in the native read extent. The original sequence context is closed from the preceding cue; it is not evidence that the new dummy SEQ was rejected.

With the old index, first available VB bytes are196608−1584−15940=179084. Native Partly receives179072, clamps to the actual103536-byte bank and marks it complete. The next chunk71848 plus12 carried bytes yields71860 (`0x118b4`), exactly the failure state's remaining field. A second Partly request71936 is rejected because that bank is already complete; the game closes VAB1 and consumes the queued start without entering custom play.

v003 adds one guarded runtime data-word patch, derived from the actual new archive, at80110138. It validates the original EXE duplicate against the original archive and rejects unrelated table edits. The payload remains unchanged; only the authenticated bootstrap patch set grows20→21. The final native transfer request103552 is clamped to103536 and returns bank1 normally. Native Partly instruction tests explicitly stub SPU I/O; separate actual SsSeqOpen instruction tests accept the dummy and check its context guards. These are boundary regressions, not audible game acceptance. The material path, not the user's setting or the source song, was wrong.

Reproducible checks: `tools/test_psf_archive_contract.py`, `tools/test_psf_seq_open_native.py`, `tools/verify_psf_native_load.py`, and `tools/verify_psf_native_keyon.py`. The latter starts from the native initialized bank, executes original SeqOpen/volume/KeyOn and actual allocator-observer hook: note program23/key34 returns voice mask1, pending KON1 and a correctly incremented lease epoch. No sound API result is fabricated in that final KeyOn path; initial CD/SPU I/O remains stubbed. It is still not an audible/gameplay measurement.
