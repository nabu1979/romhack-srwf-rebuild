# Current runtime: explicit source-lock recovery entry

This is a **baseline runtime-only checkpoint**. It rebuilds and checks the current
source-profile-v2 runtime using authenticated caller-supplied SS originals and an
already generated, exact v4 private cache. It is **not** a complete original-ROM
converter, playable game/media recovery, timing qualification or audio approval.
The separate fade/new-game-entry work is deliberately not selected here.

## What this entry changes

The production C and original test bodies are unchanged. The new Python entry
checks 70 workspace-relative authored source files against `SOURCE_LOCK.json`,
authenticates the lock itself against `lock_id.py`, then executes its own explicit
current-suite protocol. Historical stage-wide manifest/log verification is not
part of this API. It never calls the old `frozen.py` or reseals old stages; its
success must not be described as success of those older diagnostic entry points.

The old host compile referenced `timer-song-route/song_route.c`. The new entry
uses the already locked, byte-identical `immutable-bank-runtime/song_route.c/h`
copy, removing an otherwise unverified historical path dependency. Minimal-root
recovery caught this; no production C or expected result was changed.

`RESTORE_SOURCE_MAP.json` supplies exact destinations and SHA256 for all 70
sources: 35 new files plus 35 content-identical files referenced at the pinned
Git main commit. `SOURCE_LOCK.json` and `lock_id.py` are two additional runtime
files. Copy the referenced Git blobs to their declared workspace-relative paths;
a repository checkout path is not assumed to equal the required restore path.
The outer checkpoint manifest authenticates this map and the lock trust anchor.
An attacker able to rewrite code and the anchor is outside this integrity model.

## Run (Python 3, existing C compiler; no new installations)

From the restored workspace, with the private inputs described below available:

```sh
PYTHONDONTWRITEBYTECODE=1 python srwf-recovery/private/astra-common-converter/common-current/run.py \
  --mode host --out /absolute/path/to/fresh-host-output
PYTHONDONTWRITEBYTECODE=1 python srwf-recovery/private/astra-common-converter/common-current/run.py \
  --mode catalog --out /absolute/path/to/fresh-catalog-output
PYTHONDONTWRITEBYTECODE=1 python srwf-recovery/private/astra-common-converter/common-current/run.py \
  --mode mips --out /absolute/path/to/fresh-mips-output --zig /path/to/pinned/zig
```

`--mode all` runs all three. Each `--out` must not exist. All generated source,
private derived tables, assembly, native executables, objects, compiler caches,
temporary files and reports stay under this fresh output. Existing outputs and
fixed source/evidence are not overwritten. The runner checks sources again at
completion. `test_contract.py --out FRESH --descriptors CATALOG_OUT/descriptors`
checks rejection/output contracts using synthetic inputs and copied source only.

## Inputs and limits

See `PREREQUISITES.json`. Host uses the hash-pinned original `SDDRVS.TSK`.
Catalog also needs original `BGM.BIN` and the full 65-record v4 generated cache.
Every regular filename, size and SHA256 in each record is authenticated by a
complete per-record digest; missing/extra/changed files and symlinks are rejected.
The lock contains only finite hashes and owned test-result metadata, not musical
arrays or original bytes. Private cache files are **not in this checkpoint**.
The separate v4 converter/RR0 lowering/certificate source closure is a further
prerequisite to recreate this cache from originals, not supplied by this runtime
checkpoint. An old full-manifest diagnostic rerun additionally requires its own
historical payloads; this package makes no such promise.

Descriptor generation uses only the pinned source prefix of `measure.py` before
its compiler boundary. It never executes its historical object/game-link stage.
Workspace path differences in `.incbin` operands are canonicalized; non-path
mutations are not. Loader/index/disc-layout source hashes are pinned, but these
runtime modes do not claim new loader instruction-model or disc-I/O testing.

Host exercises five original scenarios under ASan/UBSan. Catalog starts, reaches
a first onset, and closes each of 65 registrations (204 native onsets, 14,580
source steps); it is not full-song playback. Its explicit 88-samples-per-step
clock is a synthetic fixture, not an inferred hardware clock. MIPS checks source
closure, sizes and opcode whitelist, not final game link, delay-slot execution,
IRQ cadence/cycle budget, actual voice contention or sound quality. LeakSanitizer
is disabled for the environment's ptrace limitation; ASan/UBSan remain enabled.

`verification.json` records final same-lock tests and a minimal alternate-root
restore with 72 source/lock files, the two original SS files and private v4-cache
hardlinks consumed read-only. It supplied no PS/BIOS, SSF core, Zig, old game
binary/object, old stage manifest or historical diagnostic report.

## Fixed source-only payload

`MANIFEST.json` is a positive allowlist. `generated/`, development logs and local
`make_lock.py` preparation are excluded. Never archive this whole directory:
`generated/` includes private original/cache hardlinks and music-derived files.
The local preparation script was used only to derive this independently pinned
lock from older fixed evidence; recovery consumes the fixed lock directly.
