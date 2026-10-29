# Compact record 31 technical-cue regression

This is a data-only compact variant of the all-65 link, for the same generic native driver. All 31 generic production object files are byte-identical to `../build-01` (`generic-objects-proof.json`). Only SS record 31 (Mio) is resident. Its route ID remains 31. No full-65 media or formal correspondence is claimed.

- `FCORE.BIN`: final linked template; 149,504 bytes; 640-byte zeroed index reservation.
- `FCORE.bound.BIN`: same template with the complete authenticated repacked BGM index. This is what the loader reads from the disc's `FCORE.BIN`.
- `SRWFMOD.EXE`: counted 32 KiB chunk loader; hard 4 MiB cap retained.
- `BGM.BIN`: only PS archive entry 14 is replaced with SS 31 as a technical cue. All other 79 entry payloads, including empty entries, are byte-identical. Explicit four-byte record alignment preserves the existing archive format and avoids unnecessary sector padding; capacity and directory guards remain enabled.
- `media-preparation.json`: exact native hook preimages, final contract, layout and hashes.
- `final-loader-test-report.json`: 19 instruction-model cases against this exact loader and bound payload; every copy-loop instruction executes. BIOS I/O, CRC calls and init are explicitly stubbed here. The parent task separately tests real linked init and lifecycle instructions.
- `media-validation.json`: exact-original authentication, sector ownership/ECC/readback checks, saved-media SHA and full reread, when media generation completes.

The repacked archive policy is `repacked-stop`: any loader failure stops diagnostically rather than pretending the shifted archive can run with the original index. There are 19 scalar native hook words plus the loader-owned SetMem8 scalar. The previous one-word index patch is replaced by a complete 640-byte transaction; thus there are 20 scalar words, not the former 21.

Original inputs, frozen checkpoints and all-65 sources/build remain unchanged. This local media is not yet native boot, IRQ, audio or musical-equivalence acceptance. No XA audio, emulator changes, original-file writes or external uploads are involved.
