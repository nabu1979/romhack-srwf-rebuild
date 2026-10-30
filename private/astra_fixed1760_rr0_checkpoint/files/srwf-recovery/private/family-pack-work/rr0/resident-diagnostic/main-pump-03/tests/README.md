# Regular MAIN pump: causal and actual-linked tests

Only this new tests directory is written. No earlier source/build/report/media,
repository, GUI, emulator state, save state, or exported RAM is changed.

## Causal result

`old71/main-pump.json` reproduces the actual deferred-close stall on core71e6:
one Stop/Close/VabClose ingress, then five ordinary IRQ/tails produce dirty0,
errors0, failed0, unknown0, seq_closed1, vab_deferred1, vab_closed0,
stop_requested1, nativebusy1, selected/sidecar pins1 and bank loaded1.
Eight actual original MAIN0x80054308 frames (22 instructions each), with no
API retry or direct service call, leave that state unchanged.

## New core8a74 terminal results

- `new/main-pump.json`: three cases pass. Regular original MAIN frames alone
  now execute native free exactly once and unpin. Native busy0 retains; changing
  busy to1 lets the next ordinary MAIN frame free once. Stationary COUNT remains
  bounded and retains the bank even while ordinary MAIN frames continue.
- `new/idle-equivalence.json`: both public SP alignments0/4 pass. Native MAIN body
  enters exactly once, and original v0/v1, ABI-preserved registers, HI/LO and IRQ
  agree with the unhooked control. Native RAM agrees except caller stacks and the
  intentional six new diagnostic counters. Modeled idle cost is2080 instructions
  versus original22; this is **not emulator timing/WCET evidence**.
- `new/active-equivalence.json`: actual queued0501007F type5 command gives the
  same native state83/countdown127, return values and RAM under both alignments.
  The original command changes HI/LO to0/127; the new wrapper preserves those
  exact original outputs across its post-service call.
- `new/quiet18/focused.json`: all18 consumed/unconsumed foreign-release quiet
  cases pass, including positive retention, actual SEoff/Flush/warm8/ENVX0,
  explicit Stop/Close/free, stationary COUNT and serial/pending negatives.
- `new/quiet18/dynamic-envx.json`: changing-positive ENVX40 ticks/334 source steps
  passes, retaining positive releases and accepting only eventual zero/quiet.
- `new/quiet18/ui-linked-completion.json`: original queued UI fade completes to
  volume0/state81, bound1 and all faults0. It does not call implicit Stop/Close /
  free by original policy; explicit lifecycle tests are kept separate.
- `new/quiet18/regressions.json`: all39 previous changed-glue/native cases pass
  on the new linked core, including actual same-ID/address/header allocation
  generation reuse with real OpenHead/BodyPartly/TransCompleted and fresh bind,
  and Stop-only second Play.

## Scope

Tests use actual separately linked source and authenticated original native
instructions, synthetic8MiB RAM/native bank/context fixtures, explicit SPU/timer
observations and BIOS/DMA endpoints. They do not prove actual GUI replay/load,
audio, physical timing, complete ADPCM/ADSR, WCET or production readiness. Direct
SE owner33 is a legal native frontend test, not GUI SE-manager identity. The
existing serial negatives inject an explicitly adversarial final emitter mask.
The original-main control restores only two entry words in an in-memory code
dictionary; no code file or candidate is patched.

Private objects/caches/binaries/assets/media and all state snapshots are excluded
from the source-only inventory. No RAM snapshots are serialized or loaded.
