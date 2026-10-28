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
