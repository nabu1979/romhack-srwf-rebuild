# Final queued-command gate: actual-linked tests

Core `09a9fa1f75e140ba187ec7dd025fb78f2682120caf32ba8befb899e9e1dda039`,
233472 bytes, 35 native scalar hook words (36 including loader SetMem8).
Only this new tests directory is written; all earlier candidates/reports/media
and runtime sources remain unchanged.

## Terminal results

`queue-gate.json` contains four passing controlled pending-command cases:

1. Physically quiet, nativebusy0: five MAIN frames leave queue count, read/write
   pointers, command word and complete native-control hash unchanged. Original
   native body/volume calls remain0. Changing busy to1 lets the next MAIN frame
   free/unpin and execute **the same queued type3 command exactly once**, without
   reenqueue, helper pumping, or API retry. A further empty MAIN frame does not
   repeat the command or native free.
2. Physical release not yet ready: three MAIN frames preserve the ring and skip
   native dispatch. Existing ordinary IRQ/tails establish quiet; the next regular
   MAIN automatically frees and dispatches that same queued command once.
3. Stationary COUNT: eight MAIN frames are bounded and retain both bank and queue,
   with no native dispatch, even after model/hardware release observations.
4. Generic RBG pending, with no selected RRD sidecar: the ring is likewise retained
   and original native dispatch skipped.

Blocked calls return0 and preserve V1, HI/LO, IRQ and the ordinary ABI under both
public stack alignments. Four additional no-held controls (idle and actual queued
type5 command, both alignments) match original return values, callee registers,
HI/LO and native RAM (excluding caller stacks and the seven new counters).

The controlled retained command is original type3 volume word0x0300194D. Its one
natural dispatch updates native controls to25/77 and pops the ring once. This is
not relabeled as an actual CD/archive load or full GUI replay test.

`quiet18/` contains terminal PASS for all18 foreign quiet-fallback cases,
40 native ticks/334 source steps with changing-positive ENVX, actual original UI
fade completion to volume0/state81 without implicit Stop/Close, and all39 previous
native lifecycle/generation/replay regression cases on this exact new core.

## Fidelity

Real linked code and authenticated original queue, MAIN, allocator, native API,
Flush and hook instructions execute. Native contexts/bank tables, SPU/timer,
BIOS/DMA events and declared negative final-mask inputs remain synthetic. No GUI,
audio, complete ADPCM/ADSR, physical timing, WCET, actual archive-load/replay or
production acceptance is claimed. No media emission, install, repository action,
state snapshot or upload is performed. Binary/cache/asset/state material is
excluded from the source-only inventory.
