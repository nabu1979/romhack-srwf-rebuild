# RR0 lifetime review: bounded native Close facts

2026-10-30 UTC. Read-only review of existing sources; only this new review directory authored. No GUI, installs, exports/uploads, repository change, original-byte/disassembly output file, media or production adoption.

## Concrete result

`test_native_close.py` authenticates the local F executable by its pre-existing SHA256 and executes original Close/owner-release instructions against synthetic 8MiB RAM. All **60 cases** pass: owners0..4 × context track counts0/1/3 × matching voices0/15/16/23.

- Native public Close `0x800F72B4` calls body `0x800F7138`; it does **not** null the owner context pointer `0x801501F8 + 4*owner`.
- It clears that owner's bit in `0x801501F0`, resets each of the configured176-byte contexts' flags at+0x98 to0 and marker+0x22 to0xFF, and queues the matching voice's native KOFF while clearing KON.
- No SPU MMIO store occurs in these cases. A Close return, native note/record cleared, and queued KOFF are **not** certificates of SPU trigger consumption or silence.
- Cases use a synthetic distinct VAB to skip the complex original per-voice volume-update helper. Original matching-owner stop executes. The report is instruction-subset evidence, not an emulator/audio/cycle test.

`native-close-results.json` contains only synthetic cases, counts, addresses inferred by the authored test and a source hash; no original code bytes/disassembly.

## Required integration guards

1. Musical off must retain native valid/live/calculated identity. Pause/cancel/Stop/Close must call a distinct bounded explicit force, not the held musical-off callback. Existing `lpr_pause` and `sln_cancel` call `sln_off`; replacing musical `sln_off` without rerouting them would defer cancellation indefinitely.
2. Existing `sln_off` preserves ownership on actual owned-stop failure. Existing `sln_cancel` subsequently discards all tail tokens: only call it after all required force calls succeeded, or retain copied post-stop tokens separately.
3. Existing `common_entry.c` calls native Close even after failed `lpr_stop` and clears active owner unconditionally. New held-RR0 admission must fail closed before that path; keep bank/context on unresolved or unknown effects.
4. Fastest-linear source candidate is exact ADSR1/2 **0x0CFF/0x5FC0**. Release low6bits0 alone is not an envelope identity. In particular, a slow attack can leave ENVX0 after8samples although the voice remains on.
5. Pinned SPU applies KOFF before KON in the same consumer sample. Thus canceled pending hardware KON can restart after KOFF, and initial four-sample KON delay also has ENVX0. A force-silence witness must exclude or outwait that race for the exact certified envelope, not trust immediate ENVX0. Separate exact emitted-KOFF consumption, >=8 qualified CPU-max samples, unchanged released srt token, no native or SPU pending own KON/KOFF, synchronized own ENVX0 and IRQ9-disabled are a conservative candidate. Failure/stationary counter retains bank; each API call stays bounded and returns pending rather than hanging.
6. IRQ9-enabled off voices can still fetch sample RAM (`spu.cpp:2176..`); bank release must not treat ADSR-off as sufficient with IRQ9 enabled.
7. Failed tracking after successful native note commit is not an absent note. Latch an unknown hold/fault so fallback force cannot lose its bank hazard.
8. A rejected recursive observer must not let the inner leave restore the outer IRQ cookie or complete the outer witness. Matched depth/entry tokens are required, even when normal supported callbacks are nonrecursive.

The parent sidecar was under active construction during this review. This note records requirements and authenticated native facts, not a final approval of an immutable sidecar hash or a runtime-adoption certificate.

## Final bounded source read

Reviewed `../rr0_native_adapter.c` SHA256 `dc6a5b56a4589078b495ae99ae53243e05c1d2f6a654ea78420fb1b0818f5903` after the parent added exact ADSR comparisons, post-commit/stale/no-authority unknown holds, recursive depth matching, one shared4096-poll budget, copied release-token retention, IRQ9-disabled guards and whole-Close native exclusion. **No additional blocking safety defect observed in this bounded read.** This is code review of those guards, not an independent full test run or runtime/WCET/audio acceptance. Parent-reported host/ASM test counts were not rerun by this reviewer.
