# Early non-RR0 failure: ENVX snapshot certificate cause

2026-10-30 UTC. Frozen source/build/media unchanged. No new GUI, media, publication or live-state export performed by this reviewer.

**Concrete cause reproduced:** frozen `released_same_bank` permits captured record+6 unchanged or0, but original native Flush writes the current SPU ENVX there on every service. A normal releasing voice can change nonzero→different nonzero. The sidecar then treats ordinary envelope progress as lost release ownership, sets failed/errors and stops score progress before any RR0 onset. The existing host `release_bookkeeping` mode2 incorrectly expected that rejection.

Authenticated F EXE SHA256: `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`. Native Flush calls helper0x800FE638 at0x800FDD48 with the record+6 pointer. The helper obtains the SPU register base from the native global, selects voice stride16; instruction0x800FE648 reads voice register+0x0C (current ENVX), and its return delay operation0x800FE650 stores that value to the caller-supplied record field. This is a live snapshot, not a clear-to-zero operation. No original bytes/disassembly are exported here.

Independent checks:
-120 original-helper instruction executions (24voices×5synthetic ENVX values) confirm exact record+6 snapshots and zero SPU stores.
-168 host assertions reproduce the frozen failure for all24voices, and validate a narrow read-only matcher. Stale epoch, changed owner, rearmed native state, nonzero auto field, pending own KON and changed shadow generation still reject. Normal and ASan/UB runs pass.

**Safe restricted remedy:** in a NEW candidate only, normalize bytes6..7 to the current record value unconditionally when constructing the local read-only quiescence comparison copy (existing age bytes2..3 already normalized). Do not mutate the retained token or original/native record, and never use this normalized copy to call tail apply or native writes. Original strict `srt_owned_locked`/`srt_apply_locked` write authority stays byte-exact and unchanged. Completion still requires matching session/epoch/bank, exact later KOFF consumption,>=8qualified samples, no own pending triggers, IRQ9off and synchronized actual ENVX0. A nonzero progressing ENVX must mean WAIT, not FAILED or QUIET.

This identifies a code-level causal mechanism consistent with the reported runtime counters; the reviewer did not independently observe that GUI run. New candidate patch/integration/runtime verification remains pending.

## Independently reviewed new candidate

New `failure-01/src/rr0_native_adapter.c` SHA256 `d2d51ce3eea67c87718032e8fc022249221f814ccdf33169caa0364c7aafd49e` differs from frozen adapter `b6906f214aa5696818418104f7d084b32c6ce2f15ae71878cb83e97428b4ff77` only by removing the erroneous record+6 unchanged-or-zero rejection and correcting its explanatory comment. The local read-only token-copy normalization was already present. Native writes, ownership/epoch checks, exact KOFF consumption, clock warmup and synchronized hardware ENVX0 completion are unchanged; strict tail-write source remains unchanged.

The corrected1129-case host matrix passes independently at O2 and ASan+UB. An additional48-case test explicitly exercises the generic non-RR0 musical-off path across all24voices, both with changing ENVX before the first KOFF Flush and after consumption. Four positive changing levels remain WAIT with zero errors; only actual ENVX0 completes. Native records remain byte-exact during read-only service and strict original srt write permission remains rejected after snapshot drift.

**Bounded patch verdict: no additional blocking defect observed for this narrow remedy.** This does not promote the candidate to actual full-song/audio/runtime acceptance. New native-instruction and real unchanged-emulator checks remain the parent task's responsibility.
