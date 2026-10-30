# Family technical source checkpoint

This source-only continuation is based on main a70516b3c27591ac50bb6a2543201ae211595be8 (published106), following72fb1b91eae322e7c5de8de0368c6cb627a52c9d (published33). See [CURRENT_STATUS](CURRENT_STATUS.md) before using a component. No new production fast-LFO/DSP2 policy is adopted.

`CHECKPOINT_MANIFEST.json` lists every payload's path, byte size and SHA256 (manifest itself excluded). `BASE_SOURCE_REFERENCES.json` contains fixed identities of284 inherited restored source paths; no duplicate old repository is supplied. Obtain the two pinned checkpoints and restore their reference closure using their own instructions. Then use a fresh target:

```
python restore_sources.py --bundle THIS_DIRECTORY --manifest-sha256 EXPECTED_SHA256 --base-workspace VERIFIED_106_RESTORE --out FRESH_SOURCE_WORKSPACE
```

The installer checks all payload and inherited hashes before writes and refuses nonfresh output/conflicting overlays. It restores source and small factual reports only. Original PS/SS images, extracted score/sample data, pinned toolchain and reference renderer remain separate authorized prerequisites for media-dependent builds/tests. Python cadence/edge and RR0 arithmetic/witness tests can run without game inputs. SoundSelect's five tests require the separately authenticated original EXE. Scout instruction/composition tests additionally need a regenerated technical pack; they do not follow merely from source restore.

## Included

Family pack build/loader-test sources and finite validation; authored SS-reference preparation/comparison helpers and metrics/hashes; RR0 isolated C/helper/test/integration material; pitch-only leaf and cadence models; independently reviewed clock scout v2 source and finite results; SoundSelect static analysis and conditional7-entry extension source/tests. Original reference audio and game contents are omitted, not replaced by manufactured test data.

## Excluded / historical qualifications

Old IRQ fixture and pre-fix PASS results are excluded following a foreign-callback teardown defect. Some authored planning documents refer to that older experiment: these references are historical context, not present acceptance. Ongoing DSP2 work and successor scout experiments are outside this manifest. Runtime finite evidence cannot establish all-song quality. Local generated binaries/media, original/copied third-party source, secrets, rawPCM/SSF/ROM/BIOS, full score arrays and performance audio are excluded.
