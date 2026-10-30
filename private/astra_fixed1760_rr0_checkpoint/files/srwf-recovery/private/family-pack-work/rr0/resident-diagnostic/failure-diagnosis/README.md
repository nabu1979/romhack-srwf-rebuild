# Native ENVX bookkeeping failure diagnosis

These scripts read the frozen linked compact9 resident and authenticated original
native executable, using the existing instruction VM. They write only this new
diagnosis directory. No frozen source, core, loader, media, game asset, GUI,
emulator state, or repository is changed.

## Causal result

- `diagnosis.json`: the old constant-positive-to-zero SPU oracle passes 40 real
  native ticks / 334 source steps. This was inadequate release-envelope coverage.
- `frozen-envx/dynamic-envx.json`: changing positive release ENVX reproduces the
  actual reported stop at exactly **100 source steps**. Tick 9 consumes KOFF for
  note 4 / physical voice 3. At tick 10 native Flush changes only record bytes
  6/7, ENVX 0x4000 to 0x2FFD. `released_same_bank` rejects the ordinary bookkeeping
  change; RRA error and RRD fault latch. At tick 13, native `sln_on` succeeds for
  note 5, but `rrd_note_committed` rejects that prior RRD fault. Strict reason 2
  (`LSP_ON_FAILED`), failed ID 5, generation 1 triggers cancellation. Runtime
  bound becomes 0, source steps remain 100, and five owned notes are forced off.
  Native fault, unresolved, and dropped stay zero.
- `frozen-delayed-envx/dynamic-envx.json`: a second explicit schedule preserves
  ENVX at the first KOFF Flush then changes it at a later Flush; it reproduces
  the same source-step100/strict-ID5 chain (first RRA error at tick11).
- `fixed-envx/dynamic-envx.json`: actual separately linked `failure-01` correction
  passes the same 40 ticks / 334 source steps with 209 positive release
  observations and 97 distinct positive ENVX values. Hazards remain held while
  positive, then clear only after explicitly supplied zero plus ordinary Flush
  and qualified sample observations. There are no RRA/strict/runtime faults.
- `fixed-envx/regressions.json`, when present with PASS status, is the complete
  prior 39-case changed-glue native instruction regression on the new build,
  not a relabeled old-core report.

## Reproduction

Run `extended.py --build <actual-build> --out <new-child-output-dir>`.
Add `--regressions` for the 39-case prior suite. `delayed_envx.py` accepts the same
arguments and supplies the delayed envelope schedule. `diagnose.py` runs the old
SPU oracle with callback/fault diagnostics. C offset constants are compiled under
the pinned MIPS ABI; caches/object files are private and excluded from source
checkpoints.

The test supplies changing positive and eventual-zero ENVX observations; it does
not claim to emulate complete ADSR/ADPCM, DMA, BIOS, DuckStation timing, WCET,
audio, full-song playback, or actual emulator acceptance. The actual native Flush
instructions perform the hardware-read-to-record+6 stores, and the actual linked
ownership, callbacks, allocator, and lifecycle instructions execute.
