# Resident allocation proposal — approval pending

2026-10-28. Read-only findings for PS1 F, exact original executable SHA
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
No expanded-memory setting, executable byte, boot media or game hook has changed.

The native whole-song prototype exceeds the observed BGM buffer; see
[measured integration boundary](PS1_NATIVE_TRIAL.md). Use a separately resident
expanded-RAM area only if the user approves that runtime premise. Keep the
original standard2MiB heap/stack and original SPU512KiB allocation discipline.

## F-specific verified geometry and reset point

Original entry800530e4, load80010000, load size135800(hex), stack801ffff0.
CRT clears low BSS80145308..80159728, derives original2MiB stack from80053194,
and calls heap initializer8010f57c at80053170. These are not candidates for
blind expansion.

Later main calls BIOS A0/9F SetMem at800671ac→8010f5cc. Its delay instruction
800671b0 is `addiu a0,zero,2`, raw file offset579b0(hex). A successful approved
resident bootstrap would have to publish an argument8 change here as part of the
complete verified patch set; otherwise the game remaps back to2MiB after boot.
Failure must leave the original2 instruction and no high-RAM hooks.

Guards:
- Call+delay800671ac..800671b4, raw579ac, length8:
  SHA256`7f7df772b0b50d58800d1e1beef696c89062d4c3d02f642a6ed3e07ccb0bb831`.
- SetMem stub8010f5cc, rawffdcc, length16:
  SHA256`c16082fd9f90383d74f80701e9d3cf4f03609b3e6ac569e517ac1aef4b66611a`.

Only one direct call/literal pointer to this stub was found in this EXE. No
literal store with offset1060(hex) was found for RAM-control MMIO. Neither scan
excludes computed writes, overlays or indirect calls.

## Predecessor lessons, not address transplantation

Reviewed self-authored NEW `tools/resident_loader.py`,
`tools/test_resident_loader.py`, `docs/DIAGNOSTIC_V001.md`.
The reusable sequence is: authenticate target geometry/hash; reversible uncached
four-bank alias probe with two patterns and reverse-order restore; bounded low-RAM
staging reads with size/CRC; copy and verify resident; check every hook preimage;
flush cache before resident init; publish all hooks only after init success;
flush again; hand off to original entry. The wrapper is boot-only, not safe to
invoke from an arbitrary sound tick. CRC is corruption detection, not adversarial
authentication.

NEW's fallback does not explicitly restore SetMem2 and its target was already
SetMem8-patched. Therefore its fallback cannot be copied as an exact2MiB restoration
proof. F's original argument2 must remain on failed publication, and bootstrap
mapping state must be deliberately restored before fallback if temporarily changed.
The probe's evidence is scoped to the documented emulator2/8MiB mapping, not
arbitrary real hardware.

Pending: user's runtime-premise approval; F-specific low-RAM staging ownership
and bootstrap implementation; selected cue/loader lifecycle; actual emulator/game
execution. This document authorizes none of those changes by itself.
