# Resident bootstrap — approved private candidate

Checked 2026-10-28. The user approved the 8 MiB runtime premise in
Slack1793161429. The F-specific bootstrap and private trial image are now built;
actual emulator/game execution and user-side configuration are not validated.
Private upload is authorized by Slack1793163010. Four split parts and a README
have been uploaded; download verification passed: all four hashes, ZIP CRC and inner CHD SHA256. The metadata
manifest upload was denied without retry. Game runtime remains unverified.
This document itself grants no additional permission.

## Selected placement and lifetime

FCORE.BIN resides at 0x80200000 and occupies 45,056 B including explicit BSS,
SHA256 `eae3ae608af8be25a9eacc98123a0868d35cd75f9965481a8ed3a70142dda6cc`.
The original 2 MiB heap/stack and native 512 KiB SPU allocation discipline remain.
Original VAB header pointers are retained by SsVabOpenHead, so the selected VH
stays in its original loader buffer rather than being reused after sample upload.
High RAM holds custom code/tables/score, not a replacement global game heap.

The selected title cue is logical49 → archive entry45, identified from the user's
save-state by complete SEQ and immutable VH matching, not by soundtrack numbering.
See [native trial and verified media identity](PS1_NATIVE_TRIAL.md). The resident
manifest is `private/resident_candidate/build.json`; decoded media readback is
`private/title_trial_v003/verified_manifest.json`.

## F-specific geometry and reset point

Target SLPS_017.27 SHA256:
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
Original entry800530e4, load80010000, load size135800(hex), stack801ffff0.
CRT clears low BSS80145308..80159728, derives original 2 MiB stack from80053194,
and calls heap initializer8010f57c at80053170. Those bounds remain unchanged.

Later main calls BIOS A0/9F SetMem at800671ac→8010f5cc. Its delay instruction
800671b0 is `addiu a0,zero,2`, raw file offset579b0(hex). Only a successful
bootstrap publishes argument8 with the verified patch set. Otherwise the original
argument2 remains and no high-RAM hook is published. The original executable file
in the candidate image itself remains byte-identical; changes are runtime patches.

Guards:
- Call+delay800671ac..800671b4, raw579ac, length8:
  SHA256 `7f7df772b0b50d58800d1e1beef696c89062d4c3d02f642a6ed3e07ccb0bb831`.
- SetMem stub8010f5cc, rawffdcc, length16:
  SHA256 `c16082fd9f90383d74f80701e9d3cf4f03609b3e6ac569e517ac1aef4b66611a`.

One direct call/literal pointer to this stub was found in this EXE. No literal
store with offset1060(hex) was found for RAM-control MMIO. Neither scan excludes
computed writes, overlays or indirect calls.

## Implemented bootstrap contract

`tools/psf_resident_loader.py` adapts the self-authored NEW loader's structure,
not its game addresses. SRWFMOD.EXE is 38,912 B. Boot-only low staging is
0x801e0000..0x801e8000; wrapper is 0x801e8000..0x801e9000. It loads
SLPS_017.27 and FCORE.BIN using bounded chunks, verifies target geometry and CRC,
and performs a reversible uncached four-bank alias probe with two patterns and
reverse-order restoration. CRC detects corruption, not adversarial replacement.

All 21 instruction patch preimages are checked before publication. Copied resident
bytes are verified; cache is flushed before initialization. Initialization must
return1 before hooks/SetMem8 are published, followed by another cache flush and
handoff to the original entry. Initializer touches only resident state and does
not invoke the game sound APIs before original CRT initialization.

On supported 2 MiB alias detection or a recoverable helper-load failure, F's
bootstrap explicitly restores BIOS SetMem2 and continues the unpatched original executable. The replaced END-only title SEQ is still silent; this does not restore original music.
Unknown target/preimage mismatch halts rather than running an unverified patch.
This corrects the predecessor's lack of an explicit SetMem2 fallback. Probe
coverage concerns the documented emulator 2/8 MiB mapping, not arbitrary physical
hardware. No global OS/emulator setting change is implied by building the image.

## Evidence and unresolved gates

Self-authored bootstrap CPU-model tests cover emitted instructions, fault paths,
CRC and 2/8 MiB synthetic mapping. Current linked FCORE initialization and bounded
play/tick/stop execute in that model, with native BIOS/sound calls stubbed. They
check BSS ownership, O32 arguments and unrelated voice-memory preservation, not
native sound hardware or game execution.

Whole-score preparation now runs while custom tick is unbound, outside a newly
acquired critical section, then revalidates context before binding. It does not
force-enable an already-disabled caller. Actual game CPU cost, interrupt behavior,
VAB/SPU retirement, SE/voice coexistence and transitions remain runtime gates.
CHD verify and decoded byte-for-byte readback succeeded; neither substitutes for
those tests. No further memory premise or unrelated game modification is selected.

The v001 BIOS-sector defect and source of its silent fallback are documented in [diagnosis](TITLE_TRIAL_DIAGNOSIS.md). v002 pads the file itself and ISO length to45,056 B; every read offset/length is sector-aligned. Actual final extracted wrapper/core pass the strict13-case BIOS-boundary model. Core CRC instructions run over all45,056 bytes in946,185 synthetic MIPS steps; this is not a gameplay or cycle-budget measurement.

The additional v003 patch updates EXE duplicate-index word80110138 to the selected archive end. Native select/load bytecode, VAB parsing/allocation and Partly transfer are exercised with explicit CD/SPU hardware stubs; corrected loading reaches bank-ready1/load-state2 and transfers the exact converted VB. Audible playback remains unverified.
