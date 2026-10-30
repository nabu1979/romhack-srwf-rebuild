# Bounded RR0 source3 diagnostic run contract

2026-10-30 UTC. **PASS_CONDITIONAL_DIAGNOSTIC_QUALIFIER; NOT RUNTIME ACCEPTANCE.**
Only this new `run-domain/` directory was authored. No original image, BIOS,
repository source, installed emulator, media, GUI or external state was changed.

## What is actually established

`rr0_run_domain.c/.h` is a concrete opt-in qualifier usable by the isolated
resident adapter. It provides a nonzero, once-per-cold-run source3 domain stamp,
read-only guest guards, and permanent invalidation. It does not acquire timer2,
read its MODE, write timer/IRQ registers, install handlers, add a Flush, or infer
CPU100 from guest timing. It is a **conditional diagnostic qualification**, not
an exhaustive proof of every writer reachable from original F gameplay.

The supported route is original boot -> normal title/menu -> the explicitly
selected technical BGM audition, remaining in that route. This is NOT a fictional
sound-only entrypoint. Original bootstrap/menu code and potentially loaded
software still execute. Battle/gameplay, arbitrary overlay transitions, debugger,
cheats, state load/save/rewind, run-ahead, live settings changes and reload are out
of domain. The source3 argument does not require normal API calls to be absent.

### Fixed source and launch identities

- Pristine F input SHA256:
  `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
- Local SCPH7000 BIOS SHA256:
  `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`.
- DuckStation revision `dd4a0eb77`, CPU100%, 8MiB RAM, no host/state/config
  transitions during the qualified interval. These are explicit launch
  attestations, not claims made by reading a guest RAM flag.
- The isolated resident and authorized scalar-hook manifest must be validated by
  its loader/build checks. The F hash identifies the pristine preimage; it does
  not prohibit the separately authenticated diagnostic hooks, nor claim that a
  subsequently patched RAM image has the pristine hash.
- `run_id` must be externally assigned, nonzero, and distinct for each cold
  launch. It is a continuity identifier, not a cryptographic authenticator.

`rqd_begin` requires all those identities plus five explicit launch assertions:
TITLE_MENU_BGM_ONLY, NO_CHEAT_DEBUG_WRITERS, NO_STATE_CONFIG_TRANSITIONS,
NORMAL_WRITERS, and IRQ9_OFF_CONTINUITY. The NORMAL_WRITERS assertion means:
within this bounded interval timer2 COUNT has no forward software writes, and
TARGET is changed only through authenticated MODE-clear-before-TARGET APIs (or
another independently qualified path). **The assumption that these are all
writers along the chosen normal title/menu route is not proved by the current
census.** A build may preserve this explicit experimental contract; it must not
relabel it an observed runtime fact or an unrestricted application proof.

### Concrete authenticated normal API evidence

`test_original_domain.py` reads only existing local original inputs, verifies
both hashes, executes the real helper instructions in the existing synthetic
MIPS machine, and writes effects/hashes only. It also verifies all seven pinned
DuckStation source hashes against existing provenance.

- Original SetRCnt entry `0x8010F73C` and BIOS relocated entry `0x15F8` write
  MODE=0 -> TARGET=argument -> generated MODE. No forward COUNT write occurs.
- Original ResetRCnt `0x8010F874` and BIOS `0x175C` write COUNT=0.
- Original GetRCnt `0x8010F7D8` and BIOS `0x16AC` are read-only.
- Indices0..2 are admitted; index3 count/config operations are rejected.
- 272 synthetic API executions pass, exercising both images, four indices,
  eight relevant mode combinations, four target values, Get and Reset.
- A fresh main-image census exactly matches existing evidence. The four aligned
  load/store words with immediate `0x5158` occur at `0x8010F758`, `0x8010F7C0`,
  `0x8010F7EC`, `0x8010F888`: SetRCnt twice, GetRCnt, ResetRCnt. Thus the known
  direct computed TARGET use of the native counter-base global is the checked
  SetRCnt, not a newly discovered independent TARGET-only writer. This syntax
  scan does not cover other pointer construction, loaded overlays or runtime code.

### Why the native API order closes the TARGET-hold concern

Pinned `timers.cpp` WriteRegister(MODE) resets stored COUNT to0 and sets its
counting delay to0 or1. Writing MODE=0 also disables reset-at-target, so no amount
of normal intervening ticking can reintroduce the two-tick target hold before
SetRCnt's following TARGET store. During this period read-visible COUNT therefore
cannot alias a newly enlarged TARGET. The final MODE store resets COUNT again.
This argument does not require instruction timing and is valid for arbitrary
TARGET values passed through that order. ResetRCnt zeroes COUNT and sets delay
at most1, also preventing a forward hold alias. Ordinary target crossings with
unchanged TARGET merely represent a value actually reached before resetting.

Consequently, within the stated writer domain, timer2 /1, /8, stopped modes,
ordinary target resets and zero COUNT resets are all safe for source3's
`floor(max(current-previous-1,0)/768)` interval lower bound. Wraps and downward
jumps discard credit. No modulo unwrap or maximum observation interval is used.
A stationary clock may never earn8 samples; that is retained-bank liveness, not
permission to substitute ENDX, callback count, wall time or void Close success.

## Actual guest checks and lifecycle integration

Construct `struct rqd_domain` zeroed at cold resident creation. Do not arm it
before normal original boot/sound setup. After native sound initialization,
before the first eligible onset, under existing native exclusion, call
`rqd_begin(&domain,&launch)` once. A repeated begin attempt permanently
invalidates even if the new arguments match; never call it per note/song.

Adapt `rra_io.stamp` to `rqd_stamp(&domain, io)`. Each successful stamp reads:

1. Native timer-base RAM `0x80145158 == 0x1F801100`.
2. Native SPU-base RAM `0x8012CFDC == 0x1F801C00`.
3. Native direct-mode RAM `0x8012D0A8 & 1 == 0`.
4. SPUCNT `0x1F801DAA & 0x40 == 0` (IRQ9 disabled).
5. Fresh synchronized timer2 COUNT low16 at `0x1F801120`.
6. The same four guard reads again, rejecting an observed mid-sample change.

There are nine bounded reads per success. No timer MODE access occurs. These
are real readable guest locations, not invented host-setting detection. The
SPUCNT check supports the separate forced-KOFF bank-hazard guard. Equal endpoint
values do NOT establish uninterrupted no-ABA continuity; that remains the launch
contract. No 8MiB or CPU100 guess is made from these reads.

Invoke `rqd_invalidate` BEFORE resident/native sound reinitialization, system or
soft reset, host timing/config change, state action, reload, route exit or
shutdown. Any guest mismatch also permanently invalidates. Previously accrued
credit is unusable once stamps are unqualified. Existing native owners, release
hazards and banks must stay held; invalidation does not clear sidecar state or
turn Close pending into success. Cold launch with a new externally assigned ID
requires teardown/reconciliation outside this live object. Native SetRCnt and
ResetRCnt alone are permitted safe counter operations, not global run resets.

There is no guest-only detector for a restored savestate that restores the
qualifier too. Therefore savestates, rewind, run-ahead and reload are prohibited,
not supposedly detected. Do not auto-rearm from a hardcoded startup flag after
one of those transitions. A genuine fresh process/reset creates a new launch
contract and must not carry bank hazards from an earlier live context.

## Checks and remaining boundary

- 65,566 host cases pass: every low16 COUNT, explicit identity/config rejects,
  missing contract bits, early/late guest mismatch, exact read whitelist,
  permanent event invalidation and repeated-begin failure.
- The same cases pass ASan+UBSan (`detect_leaks=0`, no heap allocation).
- Pinned MIPS-I compilation/opcode scan passes; final byte counts are in
  `mips-final/report.json`, no undefined symbols, no data/bss.
- 272 actual-original synthetic API executions and seven pinned source hashes
  pass. This is not a full-emulator execution or timing/audio acceptance test.

Reproduce from workspace root:

```sh
D=srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/run-domain
I=srwf-recovery/private/family-pack-work/rr0/cpu-max-clock
cc -std=c99 -Wall -Wextra -Werror -I "$I" "$D/rr0_run_domain.c" "$D/test_run_domain.c" -o /tmp/test_rqd
/tmp/test_rqd
python "$D/test_original_domain.py"
python "$D/build_run_domain.py" --out "$D/mips-new-check"
```

This supplies a usable bounded launch-contract qualifier for isolated diagnostic
wiring. It does not remove the explicitly retained normal-route writer-completeness
assumption. Production/general-gameplay adoption cannot cite this as an exhaustive
writer proof. No GUI launch, installation, media emission, savestate, upload,
publication, whole-song or listening acceptance occurred.
