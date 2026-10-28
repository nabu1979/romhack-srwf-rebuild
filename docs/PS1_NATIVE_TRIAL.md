# Native whole-song trial: current boundary

Checked 2026-10-28. A private title-cue trial CHD has been built and decoded back
for byte verification. **It has not been executed in the game or heard through
its PS1 SPU.** The user's positive evaluation of the corrected host audition
(Slack1793158363.497709) is not acceptance of this native candidate.

The user approved the 8 MiB premise (Slack1793161429) and private media upload
(Slack1793163010). Four split parts and a README have been uploaded; download verification passed: all four hashes, ZIP CRC and inner CHD SHA256. The metadata-manifest upload was denied and was not retried. This
document does not claim verified delivery, a changed user emulator/OS setting,
or successful game playback.

## Selected cue and composition

The user's title save-state (Slack1793162394.253339) identifies game logical BGM
49 as archive entry45: the complete 12,720-byte SEQ and immutable VH fields match
the original. This is a loader identity, not the soundtrack's track number32.
Only that archive record is replaced for the trial of the positively identified
「正調 ミオのじょんがら節」. Other archive records retain their content.

`srwf_trial_player` consumes source-native-retimed SFSC and sends notes through
`srwf_native_voice`, composing epoch leases with original record/shadow checks.
Own stop queues only that voice's KOF and clears its pending KON. Native allocation
can legitimately steal an original voice; preservation of arbitrary SE tails is
not proven. Original VAB loading and owner-wide Stop/Close remain in use.

The score is 20,032 B: all 1,997 events and 1,712 notes retain order; 44.1 kHz
retiming rounding error is below half a frame. The selected record contains a
28 B END-only SEQ plus marker, a retained 15,904 B VH, and 103,536 B VB. It does
not ask the original SEQ interpreter to perform the custom song.

The resident at 0x80200000 contains code, tables, score and explicit zeroed BSS;
VH remains in the original loader's buffer because the native library retains
and mutates its pointers. The original 2 MiB heap/stack are not enlarged. See
[resident contract](PS1_RESIDENT_PROPOSAL.md) for guarded bootstrap and fallback.

The tick-tail trampoline runs after native sequence processing, before busy
unlock. Original Flush occurs at tick entry, so custom events flush on the next
tick without an additional global Flush. Dispatch assumes nominal 60 Hz, not a
measured game clock. Whole-score validation runs with the custom tick unbound
and outside the newly acquired interrupt critical section; context is rechecked
before publication. An already interrupt-disabled caller is not forcibly enabled.

## Candidate and verification

Authoritative private records: `private/resident_candidate/build.json` and
`private/title_trial_v003/verified_manifest.json`. The verified candidate is:

| Item | Bytes | SHA256 |
| --- | ---: | --- |
| FCORE.BIN | 45,056 | `eae3ae608af8be25a9eacc98123a0868d35cd75f9965481a8ed3a70142dda6cc` |
| SRWFMOD.EXE | 38,912 | `f704d81b46f48780885175e3fd12dd6b59a4761d5878a7c12ed8d9ffd92c5962` |
| Trial CHD | 327,354,248 | `e9077c363ff25c4d4486e95577d72e2ebd6ae635e65d48be11d2071b189bb9dd` |

The bootstrap contract contains21 guarded word patches:20 instruction words (hooks/SetMem)
and one EXE duplicate-index data word. These are not21 independent hook sites.
CHD verify/extract succeeded. Decoded raw SHA256
`78c845788980f5dec1d72af735b14324605a00af3553508bf832c0a21601ea3a`
exactly matches the authored raw image. Re-extracted FCORE/SRWFMOD match the table;
SLPS_017.27 remains byte-identical to original SHA256
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
Extracted BGM.BIN is 13,831,376 B, SHA256
`e0f07c227848a01d9505ff33c35a5f6d39f3dc463e03a5e2c9f9058d31b6c384`.
These are container/content checks, not emulator or gameplay checks.

## Executed source and linked checks

- Whole-score 60-second fake-native fixture: 2,297 note-ons, no fixture drops or
  steals; unrelated voice23 record/shadow unchanged. Restart, pause/resume and
  generation handling have host checks, including sanitizer suites.
- Current FCORE executes in the self-authored synthetic MIPS model: initializer
  returns1, clears its 2,448 B BSS, leaves original voice RAM unchanged, preserves
  callee-saved registers/GP, and has no modeled load-delay hazards.
- Actual linked play → tick → allocator observer → stop reaches two note-ons;
  O32 velocity/pan stack arguments, leases and unrelated record/shadow preservation
  are checked. Original BIOS/sound APIs are explicitly stubbed. This is not PS1
  hardware execution or proof of native allocation/interrupt behavior.
- Freestanding MIPS link has no unresolved symbols or final relocations. This
  establishes linkability, not runtime cycle/stack budget.

## Remaining acceptance gates

Game boot/playback, actual CPU load and tick cadence, concurrent SE/voice,
loops and transitions, and safe SPU/VAB retirement before reuse remain unverified.
Source-derived ADSR fit has not been heard through this game. LFO is approximate;
release voices cease receiving custom CC/LFO updates. This first trial is dry:
source DSP/reverb is not reproduced. These limitations are not presumed unavoidable
hardware differences. User runtime evidence is required before native acceptance.

The v001 BIOS-sector defect and source of its silent fallback are documented in [diagnosis](TITLE_TRIAL_DIAGNOSIS.md). v002 pads the file itself and ISO length to45,056 B; every read offset/length is sector-aligned. Actual final extracted wrapper/core pass the strict13-case BIOS-boundary model. Core CRC instructions run over all45,056 bytes in946,185 synthetic MIPS steps; this is not a gameplay or cycle-budget measurement.

The additional v003 patch updates EXE duplicate-index word80110138 to the selected archive end. Native select/load bytecode, VAB parsing/allocation and Partly transfer are exercised with explicit CD/SPU hardware stubs; corrected loading reaches bank-ready1/load-state2 and transfers the exact converted VB. Audible playback remains unverified.
