# Source-only inventory hygiene

This directory is an **inventory, not a copied source bundle or publication**.
All source paths in `inventory.json` are relative to its explicit
`resident_diagnostic_root`. Hash/size checks authenticate existing local files;
no listed build, emitter, test or GUI procedure was executed. Only the local
inventory generator ran. Frozen source/manifests and media01–05 were not edited.

## Positive selection

Start only from the 13 pre-existing `SOURCE_ONLY_MANIFEST.json` allowlists.
Resolve their mixed path conventions against the three plausible local roots,
then accept only the unique path matching BOTH stored SHA256 and byte count.
Two otherwise ambiguous names are resolved by those pinned identities, not by
filesystem ordering. De-duplicate by canonical relative path, retaining every
manifest provenance claim. Different paths with identical contents remain
separate versioned source files; they are not silently collapsed.

Apply the stricter current exclusions even where an older positive manifest
listed a file. Add only explicitly reviewed media01–05 outcome prose, the
parent's current-music-plan files and the new safe scalar summary. Existing
input manifest metadata is recorded separately and does not enlarge the file
allowlist. Supporting snapshot files are counted separately from existing
source candidates, avoiding recursive self-hashing of `inventory.json`.

Allowed material: authored C/H/ASM/Python and authored analysis/protocol prose;
compact structured test results consisting of labels, counts, booleans, own
scalar fields, addresses, offsets and artifact hashes. Minimal scalar native
hook-address/authentication constants embedded in authored source are part of
the test/integration implementation, not copied executable/index/media payloads.
Authored diagnostic address maps are permitted; original song/profile/index
arrays are not. The current registration census is count/classification metadata,
not an exported musical score or microprogram.

## Exclusions (not a delivery manifest)

- ALL original ROM/BIOS/executable bytes; sample/ADPCM, waveform, score/stream,
  microprogram, generated assets, sample/profile/bank/index tables or payloads.
- ALL BIN/CUE/CHD/EXE/ELF/object/shared-library/archive/media/audio/image files,
  PNG/screenshots, caches, raw logs, runtime/instruction/tick traces and state/
  RAM/savestate snapshots.
- Entire build/generated/cache directories; no source-list glob can pull them in.
- Full `preparation.json` / `emission.json`, loader contracts, hook-plan/index
  preimage data and all 640-byte original index bindings. Existing safe reports
  may contain only their SHA256 identities or counts, never their bytes.
- Raw own-byte GUI decode documents, even when only our diagnostics are shown.
  They stay private as their authors specified. Only the scalar-only summary
  and already safe terminal outcome prose enter the allowlist.
- Prior manifests' per-tick/episode/boundary trace JSONs and the detailed
  source-derived per-sample address-closure table. Safe summaries/code/hashes
  remain available; excluded files are not copied, rewritten or removed.

A positive inventory is not legal/permission clearance or a promise that all
future files are safe. Do not publish a directory recursively; review precisely
the final file allowlist and obtain the separate required owner approval.
Prior 105-file approval remains pending/unchanged. Earlier saved batches do not
authorize this one. Latest CHD/parts-only Drive instructions concern future
music deliverables, not repository/source publishing or extra manifests uploads.

## Meaning of verification

Zero drift means stored file hashes/sizes match the pinned input manifests at
collection time. It is not a software test pass, new normal boot, full-song,
all65 audio, No17 listening, timing/WCET or production acceptance. Existing
historical reports preserve their chronology and limitations; a preparation
report saying NOT_BOOTED is not the final runtime verdict. Read `gui-summary.md`
and current-music-plan for terminal scope, corrections and remaining work.

`inventory.json` records counts, byte totals, per-file SHA256, provenance,
explicit filtered candidates, read-only input-manifest checks and a deterministic
file-set digest. It contains no media/index preimages or raw trace values.
The generator rechecks all pinned manifest and addition identities, UTF-8/NUL
hygiene and path/suffix boundaries. These checks supplement, not replace, the
positive content review. No software feature/test/media/GUI/remote action is
part of this snapshot.

## Restore/build boundary

This is **not a fresh standalone restore or rebuild pass**. Rebuilding still
requires authenticated base source checkpoints, caller-owned originals and
private regeneration of canonical cache/assets. Those dependencies are not
supplied or republished here. Historical manifests are hash-checked provenance,
not permission to include their filtered raw traces; this stricter snapshot
cannot by itself restore every historical diagnostic output. No restore/build
claim is made and no extra build/test was requested or run.

## Frozen collection counts

13 historical manifests contribute 313 verified claims /269 distinct paths,
with44 duplicate path claims. Eleven trace/detailed sample-table candidates are
filtered, leaving258 paths. Five terminal outcome documents and seven reviewed
current-plan files add12, giving270 existing source/report files. Three new
snapshot-support files bring the positive allowlist to273. The generated
`inventory.json` is a fourth new local artifact and is deliberately not included
in its own allowlist digest. All13 raw GUI decode MDs stay outside the allowlist.
These are inventory cardinalities, not approval-batch or music-acceptance counts.
