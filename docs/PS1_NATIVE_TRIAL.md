# Native whole-song prototype: current boundary

Checked 2026-10-28. These sources are not installed in the game. No playable
media or PS1 execution is claimed. The corrected host audition was positively
evaluated by the user (Slack1793158363.497709); this is not whole-game acceptance
or evidence that all remaining differences are inherent hardware differences.

## Implemented composition

`srwf_trial_player` consumes source-native-retimed SFSC, sends note-on through
`srwf_native_voice`, and composes epoch leases with original record/shadow checks.
Own stop queues only that voice's KOF and clears its pending KON. Native allocation
can legitimately steal an original voice; preserving arbitrary SE tails is not
proven. VAB/SEQ initialization and retirement remain caller obligations.

`ss_prepare_native_trial.py` creates private 20,032 B SFSC and 2,514 B constant
tables. The nominal converted package remains unchanged. All 1,997 events and
1,712 notes retain order; 44.1kHz timestamp rounding error is below half a frame.
Source TL/pan equations are tested independently. The source-derived ADSR timing
fit has not been heard through a PS1 SPU. LFO is a bounded approximation; release
voices cease receiving custom CC/LFO updates. Reverb is not added by this dry
prototype. These limitations differ from the corrected host renderer.

The tick-tail trampoline runs after original sequence processing, before the
original busy unlock. Original Flush occurs at tick entry, so custom events flush
on the following tick, without a second global Flush. The prototype dispatch uses
nominal 60Hz, not a measured game clock. The allocator-exit observer must be
installed and reside safely throughout playback. Neither trampoline is activated.

## Executed checks

- Whole-score 60-second fake-native integration: 2,297 note-ons, no drops or
  steals in this fixture, unrelated voice23 record/shadow untouched.
- Active restart retires old voices; generation and note IDs remain monotonic.
  Tick unbind stops the old player. ASAN/UBSAN pass; LeakSanitizer unavailable.
- MIPS-I freestanding link: no undefined symbols after self-contained compiler
  memcpy/memset helpers. Compiler calls MIPS-I support experimental. Linkability
  is not CPU execution, cycle/stack budget or ABI hook verification.

## Placement gate

`tools/build_native_sizing.sh` links at a hypothetical 0x801a0000 solely to measure
size. It is **not a placement recommendation or installer**. Initial result:
text/constants17,466 B, data8 B, BSS2,432 B; aligned occupied span19,920 B.
Adding score20,032 and staging VH15,904 totals55,856 B, exceeding the observed
48 KiB BGM buffer by6,704 B before bootstrap/stack. This is a local buffer limit,
not the PS1's total RAM limit. No expanded-RAM premise has been enabled.

The original VAB loader retains VH/program/tone pointers (stores8010203c,
801020e0,80102144; later reads80101688/694/6a0) and mutates that header. VH cannot
be freed after sample upload. Collapsing channel-duplicated programs might save
7,168 B now that exact voice controls exist, but leaves only464 B and still does
not solve persistent bootstrap/hook residence; it is not the selected deployment.

Next gate: establish resident allocation and loader start/stop lifecycle, then
produce a bounded in-game trial. Actual concurrent SE/voice, loops, transitions,
CPU timing, SPU RAM retirement and sound quality remain unverified.

Resident mapping prerequisites are recorded in [the unactivated proposal](PS1_RESIDENT_PROPOSAL.md). Expanded-RAM approval remains pending. Full recheck:69 Python tests (one private-input test skipped by working-directory guard),5 PS1SEQ tests, and three ownership/native C sanitizer suites passed.
