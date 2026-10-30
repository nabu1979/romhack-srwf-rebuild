# Changed-resident MIPS integration tests

`test_resident.py` reads the locally authenticated original executable and the
new diagnostic resident, installs only preimage-checked scalar hooks in an
**in-process synthetic instruction model**, and executes real linked C/ASM plus
original native instructions. It never writes original bytes, RAM/state images,
media, disassembly or audio. Synthetic RAM clones remain in memory only.

```sh
python test_resident.py --build ../build-compact9-final
```

The compact9 build uses the same changed glue as the full65 build but avoids an
unrelated, very long full-catalogue boot scan. Its actual boot and record9 start
validators still execute; they are not stubbed. Test source units are checked
against the selected build's source hashes. Struct offsets are compiled with
the pinned MIPS ABI rather than inferred from host layout.

Public assembly/native entries exercise incoming SP modulo8 =0 and4. Direct
internal compiled-C callbacks use the required8-byte O32 alignment; invoking
those directly at modulo4 would be a test-driver ABI violation, not a valid
product failure.

## Scope

- Eight actual ordinary native ticks start the original-duration record9 source
  clock and reach real original native KeyOns/allocator callbacks.
- A known source-derived eligible RR0 event then traverses the actual changed
  strict on/off callbacks for focused musical hold, exact ordinary-Flush KON
  consumption and ENDX/native-release checks.
- Actual Stop, sequence Close, VAB Close, allocator free-mark/count changes,
  occupied VAB-open refusal, and MAIN-only deferred free execute unmodified
  original native instruction paths. The allocator's coalescing stage uses a
  declared synthetic maxindex=-1 fixture, not a fake free callback.
- Pause, failed/repeated Close, stopped COUNT, ENVX wait, MAIN allocator busy,
  observed allocation/header/loaded identity changes, run-domain invalidation,
  same-VAB foreign allocation/Stop history and pending Play are adversarial
  lifetime cases. Stop-only quiet replay validates a second real player start.
- A cold pre-bind native bank is opened/transferred, foreign-played/stopped and
  closed through the guarded generic path. Pending Open/Play is refused. After
  exact KOFF+warmup+ENVX0, MAIN executes real free/coalescing; actual OpenHead
  reallocates the same ID/address/header tuple. Original BodyPartly and
  TransCompleted then execute using an explicit synthetic DMA/BIOS completion
  event. Generation increments, history resets, and real RRD bind/onsets pass.

## Limits

The SPU model implements the pinned pending-half-register/event ordering needed
for these tests, **not ADPCM decoding or audio**. ENDX and selected ENVX outcomes
are supplied test observations. Its counter advances one supplied synthetic
master tick per interpreted instruction, plus explicit advances; this is not
DuckStation cycle timing, WCET or an actual timer measurement. The VAB lookup
and heap geometry and BIOS critical endpoints are explicitly synthetic.

This is focused changed-glue execution, not whole-song native playback, full65
boot execution, actual allocator/SE-contention acceptance, GUI/audio validation,
media generation or production adoption. Unobserved hostile host/configuration
ABA is not claimed; the ordinary original occupied-VAB-open path is checked.

`resident-tests.json`: **39 final linked cases pass**, including the generic
close/reallocation/transfer/admission chain and both public stack alignments.
`resident-v6-partial-tests.json` preserves the earlier34-case pass plus the
explicit Stop-only replay blocker; it is not a final/adoption pass. Local `.o`,
cache and executable files are excluded from source-only checkpoints.

Additional scoped regressions: `test_native_stop_pitch.py` proves in30 original-
instruction cases that native Stop/Close does not zero hardware pitch.
`test_zero_env_release.py` checks150 relevant pinned-source transition cases,
including infinite-release counter0 and the old-pending-KON override adversary.
These are explicitly separate from actual emulator/audio acceptance.
