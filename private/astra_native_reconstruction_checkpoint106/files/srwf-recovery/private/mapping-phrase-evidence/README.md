# Private F/F long-phrase evidence

This fresh workspace is an offline, source-auditable **confidence shortlist**, not the lost mapping table, frozen SS33 work, a production map, or an audio-quality approval. No originals, reconstructed driver, media image, cue-routing code, repository snapshot, or external service were changed.

## Results

- All **60 nonempty PS F** entries and **65 SS F registrations** are searched without index/title priors. The reverse index retains all 65 registrations, including SS33 and SS60 separately.
- Strict semitone + onset-rhythm evidence yields **12 strong/distributed**, **19 long-phrase/partial**, **14 limited/conflicting**, **1 identical-payload tie**, and **14 no-distinctive-long-phrase** PS rows.
- Strong PS→SS shortlist: **6→6, 7→7, 8→8, 9→9, 15→15, 17→17, 18→18, 31→35, 37→41, 41→45, 43→47, 54→58**.
- Exact source witnesses include 376 consecutive notes for PS6→SS6, 275 for PS9→SS9, and 193 for PS37→SS41 (the latter transposed one octave). Each strong pair has 5–16 coherent, non-overlapping note runs across multiple channels. Source event indices, native ticks, SS byte offsets and reconstructible hashes are in the JSON.
- The supplementary octave-tolerant scan adds strict-gate candidates PS20→SS20 and PS36→SS40, but is explicitly weaker pitch evidence, not independent corroboration.
- SS31 (Mio, according to inherited audition context) has **no qualifying distinctive 12-note pitch/rhythm run in any PS entry in either scan**. This does not prove absence; no PS destination is guessed.
- **454 witness records** are re-audited directly to hash-verified originals. **22 tests** cover transforms, counterexamples, ambiguity, source locators, all-65 reverse coverage, no adoption, and original integration. The prior 15-test inventory suite is also rerun independently.
- Formal mappings adopted: **0**. Strong source evidence need not be held indefinitely solely for missing confirmation clicks; production adoption is simply outside this task's authority. Titles, cue roles and rebuilt playback remain separate questions.

## Files

- `phrase_evidence.py`: self-contained research logic using three pinned existing parser modules. Originals are parsed in memory. No cached-score inputs are needed.
- `test_phrase_evidence.py`: finite synthetic/original tests.
- `reports/PHRASE_EVIDENCE.json`: full source provenance, methods, all 60 PS rows, all 65 SS reverse rows, all nonzero alternative metrics, stored witness locators, qualifications.
- `reports/CONFIDENCE_SHORTLIST.md`: readable shortlist, explicit representative witnesses, all-row table and precise grouped unresolved requirements.
- `reports/TEST_RESULTS.txt`, `reports/PRIOR_INVENTORY_TEST_RESULTS.txt`, `reports/VALIDATION.json`: executed verification.
- `SOURCE_ONLY_MANIFEST.json`: exact local authored/report allowlist. It is **not** publication approval.

`explore.py`, `*-exploratory.txt` and Python caches are private preliminary work and are not part of the allowlist. No score arrays, original media, raw RAM, audio, or asset bytes are in the deliverable allowlist.

## Reproduce

```sh
cd /workspace/scratch/879b949cdddc/srwf-recovery/private/mapping-phrase-evidence
python phrase_evidence.py
python -m unittest -v test_phrase_evidence.py
python phrase_evidence.py --audit-report reports/PHRASE_EVIDENCE.json
PYTHONHASHSEED=17 python phrase_evidence.py --output /tmp/srwf-phrase-repro17
cmp reports/PHRASE_EVIDENCE.json /tmp/srwf-phrase-repro17/PHRASE_EVIDENCE.json
cmp reports/CONFIDENCE_SHORTLIST.md /tmp/srwf-phrase-repro17/CONFIDENCE_SHORTLIST.md
```

Expected inputs are existing sibling/private PS and SS `BGM.BIN` paths in the script defaults; `--ps-bgm` and `--ss-bgm` accept explicit local paths. Both SHA-256 hashes are required to match. Existing recovered parser files are checked against pinned Git blobs at commit `11aa48f1be83cddcd5585bd24e0b612d1bf746a1` before execution.

## Interpretation and stopping point

The finite objective is a narrow source-grounded shortlist and exact unknowns, not an invented complete map. Timing coverage is the union of note-run intervals—not a percentage of all notes or voices matched. Every confidence rule is an uncalibrated conservative research threshold. Strong composition correspondence does not validate timbre, reconstructed driver behavior, wall-clock tempo or game event routing.

Remaining source evidence is grouped, not 60 approval requests: arrangement-tolerant melody/voice or original cue-context evidence for unresolved entries; specific SS-only/replacement policy if a source has no PS counterpart; SS33/60 call-site semantics only where routing needs to distinguish them; original call-site/lifecycle evidence for short PS67/68. The JSON identifies all memberships exactly. No user decision or title is silently inferred.
