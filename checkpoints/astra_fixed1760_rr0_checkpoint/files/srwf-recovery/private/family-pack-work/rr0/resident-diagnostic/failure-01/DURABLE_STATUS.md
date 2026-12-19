# First normal-boot failure: bounded ENVX certificate correction

2026-10-30 UTC. **ACTUAL IMAGE FAILED; LOCAL CORRECTION PASSES LINKED39/HOST/INDEPENDENT REVIEW; ONE SEPARATELY AUTHORIZED CORRECTED PRIVATE IMAGE VERIFIED.**
The frozen parent source/build/media and69-file inventory remain byte-identical.
No GUI action, runtime RAM write, workaround/retry, savestate, upload, repo write
or production adoption was performed by this diagnosing worker. Root's GUI
owner ran ordinary Stop/closed the candidate after the first failing snapshot.

## Observed primary failure

Normal cold title/options -> SoundTestNo16 Play ONCE reached record9/custom session1,
then stopped dispatch at100 source updates: bound0/fault1; entry trial_fault0.
RRD bound1/fault1, bank1 native generation5. RRA forces5/errors32/failed1,
consumed0/releases0/unknown0. Qualified clock active1/reason0. Generic native
bank retirements had completed5 times and no close was pending. These were
bounded read-only diagnostic counters, not a dump/state. Full transcription is
`actual-failure-counters.json`. GUI owner rechecked its existing screenshot only:
RBG.bound is1/producer_fault0; earlier bound0 was a transcription error, not a
native lifetime-guard disable. No reopen/retry was used to correct that value.
Additional strict failure/id fields were not read before ordinary rollback;
no reopening/retry was requested to fill that gap.

## Concrete cause, not startup/pending speculation

First certified RR0 source note is much later (score tick3935). Early ordinary
non-RR0 musical gate-offs use the generic force/KOFF bank hazard path. Its
`released_same_bank` read-only certificate incorrectly permitted record halfword+6
only unchanged or0. Authenticated original native Flush helper0x800FE638 samples
current SPU ENVX and stores it into record+6 on EVERY Flush. Normal Release has
positive->different-positive progression. The code rejected that as loss of
release authority, latched RRA/then RRD faults, and the next source note commit
was refused. Previous synthetic SPU release changed0x4000 directly to0; the
8-tick regression horizon also stopped before these ordinary release events.

Independent native120-case and host168-case cause checks are documented in
`ENVX_CAUSE_REVIEW.md`/`ENVX_CAUSE_REPORT.json`. The old host mode2 incorrectly
encoded nonzero ENVX progression as an expected rejection.

## Narrow NEW candidate

`src/rr0_native_adapter.c` removes ONLY the read-only record+6 restriction and
normalizes that local comparison copy to the current native bookkeeping bytes,
just as age halfword+2 was already handled. Retained token/record are not mutated.
Original `srt_owned_locked`/`srt_apply_locked` strict write authority is unchanged.
Still required: exact session/epoch/inactive native lease and record identity,
consumed later KOFF, >=8 conservative qualified samples, no pending own triggers,
IRQ9off, and synchronized ACTUAL hardware ENVX0. Positive envelope progress means
WAIT with retained bank, never QUIET or permission to write/free.

`build_envx_fix.py` builds a NEW source override only. Compact core229376 bytes,
SHA98426cc26850d3aa252edc83ef388bf6c89eab2777d0240277e08b4ae688f3d5;
full65 core4063232 bytes, SHA601bb282077218b915e60d632d4ec5a9e19c02f0b728ba6d0028d7753147efb7.
Only the adapter object differs from frozen compact;43 other objects are exact.
All41 code objects compact/full match;14 full VAB refusals/capacity contract remain.
Metadata33 native scalars+future loader SetMem8=34 and160 index words still pass
source/preimage checks; no loader/media bytes have been regenerated.

## Tests and remaining gate

- Frozen error reproduced48 all-voice cases: consumedKOFF then positive change
  falsely faults; firstKOFFFlush positive change never establishes its baseline.
- Corrected1129 host assertion groups pass normal and ASan+UBSan, including48
  positive-changing ENVX hold/actual0 completion cases and unchanged strict writer
  denial. Independent additional48 ordinary non-RR0 musical-off cases also pass.
- Frozen40 native ticks/334 source steps pass with the old instantaneous-zero
  oracle, confirming that oracle masked the real native bookkeeping contract.
- Exact frozen linked/native causal reproduction: tick9 KOFFbaseline, tick10 first
  RRAerror with ONLY record bytes6/7 differing, tick13 next onsetID5 allocated then
  `rrd_note_committed` rejects latched fault; strict ON_FAILED2/id5/gen1 and source
  steps EXACT100, matching the GUI. Nativefault/unresolved/dropped remain0.
- Corrected actual linked/native dynamic-positive ENVX run passes40 ordinary
  native ticks/334source updates,209positive observations and no fault. Bank stays
  held until explicit actual hardwareENVX0 then clears normally. No source/native
  instruction bypass was used. Reports are under `../failure-diagnosis/` and a
  source/hash/count-only summary is `causal-summary.json`.
- Corrected full39-case actual linked/native matrix PASS, public stack alignments
  0/4, including stoppedCOUNT force/pause/Stop/Close, ENVXwait, Stop-only replay,
  real VABfree/coalescing -> SAME ID/address/header OpenHead -> BodyPartly and
  transfer-completion -> native generation2 -> fresh RR0bind/onsets. Terminal
  exit0/no active VM; `../failure-diagnosis/fixed-envx/regressions.json`.
- Root separately authorized ONE corrected private media02 after these causal
  tests. Exact loader19cases and fullsector verification PASS, then one exclusive
  image emission/readback completed. ImageSHA76094dbf294974149583cda18744c92591f6d52e3bc5bf55ca9b559a243d662c.
  Same selected bank/BGM bytes/layout/native hooklocations as media01; only approved
  adapter object/dependent linked addresses changed. Original failed media01 and
  69/25 frozen inventories remain unchanged. No upload/repo/GUI by this worker.
- `../media-02/NORMAL_BOOT_PROTOCOL.md`/counter map delivered root/GUI owner. Finite
  normalflow must pass100updates, then firstRR0 scoretick3935 and actual certified
  consumed/natural counters within120s, then normalStop/replay. Actual corrected
  boot/audio/full-song acceptance remains GUI owner's gate, not claimed here.
