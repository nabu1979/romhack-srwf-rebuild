# Independent complete DSP2 diagnostic-chain review

2026-10-30 02:06 UTC. **GO for one bounded, private, local record10 checked-matrix
diagnostic media/audio comparison.** No remaining concrete source blocker was
found after the fixes below. This is NOT production/default admission, exact
SCSP equivalence, physical-clock qualification, listening acceptance, or a user
demo. Canonical51/14 and the existing default record10 refusal remain unchanged.

Root and both implementation owners received this decision immediately after
the final independent checks, before this note was written. Reviewer performed
no GUI, media installation, or external writes.

## Exact final reviewed chain

- Checker `524e0ba69af3f3a11acbe3417ac785758ffcd47a2f45ae8016feca1a833e25b6`.
- Certificate `5e686c1aa8e97bdf7fda588d9e2a2ee85f6ee39ce206fd9ce7ebba23b29e6843`.
- Stager `bb13f5353fea2753ff836711f28ed32dbdb23146c79be10cbce57080a5a50b0f`.
- Linker `f2b5892d54ef98bef8ae70c12b0f1de0a656b33bb6d8fbbdd42fdd1147b08c57`.
- Resident bank `ee464131728feb7f34f0fa4b245eef825cee33816f3206b53c390e9ea19e266c`.
- Resident bank header `74d076c4e2cc7cb5d10e836c22c4f1069548b1fa27c93b0542d02c2e8401eff1`.
- Internal header `9e5e8297cbc22535bbd95ff16077688c2dd44d0708e419941877743026d24c2d`.
- Current common player `baf08301dfea7d4134bcbf48d18a2b31704308c6f39d2a467e722f2c9554e7cc`.
- Common player header `9155dfc7372836406134424868a6cc244a72bd44b96a423d6a2fe7444e86955d`.
- Common runtime `9909cacebbe42059b5950230618200888f5d8ce747c34edc7652f5d910f5c6e8`.
- Existing reviewed calculator/LFO four-file identities remain those in
  isolated-runtime-probe/INDEPENDENT_RUNTIME_REVIEW.md; no changes since its
  independent all65 regression.

Independent fresh output `candidate-stage/independent-review-diagnostic-link`
has a report AND ELF byte-identical to owner `candidate-stage/link-v6`:

- ELF `9f5bd0b4370afa16664cfdc8c5f50c24b6f78341b456c9f4da78eac794d41e62`.
- Build ID `4b948f7f207989f1f05b71549a7fc8c5560b48561174fffa0314b7680fb58b2f`.
- VH `1e08b546ac4c2432bcc2c3e539e2a72b1a1ba403529ac75ae76e0fe6a2f0817f`.
- Resident446464/530160 bytes, margin83696; explicit ELF init entry,40 MIPS-I
  opcode scans, no unresolved symbols;23 exact linked sidecar rows and6 catalog
  associations are read back from ELF within authenticated immutable bounds.

The build seed now includes changed runtime/resident headers, native-entry
headers, checker, stager/linker, family generator and pinned source lock as well
as compiled source closure, certificate and staged VH. Identity remains a
caller/loader-authenticated build identifier, not a cryptographic runtime bank
measurement or protection against arbitrary writes to supposedly immutable RAM.

## Certificate and bound review

The certificate reparses pinned BGM/driver/EXB and checks decoded MPRO/COEF
memoryless def-use topology. It freshly checks pruned region mapping, actual
SFSC total order/durations/groups and actual data-only profile routing/TL/bias/
LFO/velocity/range arrays. It recomputes signed16 input bounds, selected source
state fixed point, complete gate+release+2jitter periodic support, fixed effective
pan, Q16 arithmetic/headroom and exact artifact/dependency identities. Emit
recomputes all evidence; claimed/rehashed success JSON cannot emit a sidecar.
Target pitch/keyfit fidelity is bound to exact supplied artifacts but is not
re-proved by this DSP checker.

The reviewed numerical results remain672 first/544 steady, threshold±723,
max native voice volume3647/16383 and max lifetime190908 samples below one loop.
Sparse sweep covers one extra future control traversal for final tails. Existing
independent transfer/release/matrix evidence is reused, not promoted to audio.

**A real contract loophole was fixed:** total note/controller order and only
bounded onset/KOFF timestamps did not bound an otherwise much-later controller
entering an old release. Final exact contract explicitly bounds every score
note/controller/program/bend dispatch and derived KOFF, while preserving total
serialized order, within the SAME±4410 globally shifted nominal timeline.

Its clock domain is **original source SCSP/EG and score44100-sample units**.
For a controller C and KOFF K, assume tC=t0+nominalC+deltaC and
tK=t0+nominalK+deltaK, both deltas in[-4410,4410]. If nominalC exceeds
nominalK+tail+8820, then tC exceeds tK+tail, justifying the future-CC cutoff.
This condition has NOT been physically measured. Neither nominal native cadence
nor the IRQ latency scout establishes it, and it is NOT a target physical-SPU
timing certificate. It is an explicit conditional source-linearization model
for this approximate diagnostic, not an obstacle requiring universal-clock
research before trying the safe candidate.

Independent24 normal and24 optimized-Python tests passed for the algorithm/
all-dispatch contract; final metadata/domain-specific contract rejection,
recomputation, relocated inputs and normal/-O CLI byte reproducibility also pass
independently. Stager/linker explicitly reject -O/-OO because their unchanged
upstream canonical verifier relies on assertions. Final link uses normal mode.

## Resident association, routing and ownership

New policy3 range-checks per-song association, header and row spans/domains
before publication, snapshots every interpreted row field (total≤256 rows),
and checks pointer/header/row identities before selected start. Pointer changes
are compared before dereference. Legacy start cannot consume an effect ticket.
An explicitly null noncandidate association may use legacy arithmetic within
policy3, so the authenticated generated association is essential: final link
readback proves record10 selects the exact emitted effect and the other five
technical songs select null. There is no record10 dry fallback in this chain.

Stage recomputes the certificate rather than loading an old success flag;
DSP2 EON is off because wet is represented by the matrix, not because bus2 is
declared unread.29 native tone-mode lanes are read back; existing bus1 EON
choices are preserved. Samples remain106800 bytes, with no extra voices,
ADPCM or SPU work RAM. Current callback entry is preserved; native ownership,
generation, transaction and stop routes are not bypassed.

Independent ASan/UBSan resident tests pass, plus extra adversarial rejection of
unknown policy, invalid active/pan/Q16, all-null associations, unreadable changed
header/row pointers and even changed inactive-row snapshot fields. Rejected
selected starts leave owner and native shadows unchanged. Prior independent
prospective live/tail control and foreign-owner cancellation tests are reused.

An independent real-record10 host replay uses the FINAL emitted six-song
association and sidecar through policy3 start, live/tail player and existing
native ownership fixture. Both repeated-step and callback modes agree through
first+steady:3952 onsets,72782 source steps,8715 callbacks, pause/resume and
owned stop. It asserts exact record_effect selection and legacy-start rejection.
ASan/UBSan pass. Fake round-robin allocation includes388 steals and is not proof
of actual SPU allocation, physical envelopes or quality. Full all65 null-policy
tests were NOT repeated; the already independently verified byte-identical
results remain applicable to the unchanged four-file arithmetic/LFO seam.

## Actual diagnostic scope and stop conditions

Package ONLY the exact final identities through fresh normal-mode loader/layout
and original hook preimage/postimage checks, never stale linked addresses.
This is the ordinary packaging safety requirement, not a new open-ended review
project. Keep native CD/SE/voice paths and private source assets unchanged.

Proceed on standard DuckStation8MiB with the existing bounded same-driver
comparison/stop/restart/voice/SE checks. Observe actual progress, audio, allocation
and terminal stop; on fault, stop rather than repair/reacquire an unknown owner,
and cold-boot/verify the unchanged baseline afterward. Actual source/target
mixing, SFX injection, physical timing, clipping, interpolation/EG/LFO differences,
source integer floors and omitted wet latency remain diagnostic outcomes or
explicit approximations. No exact-source or final F acceptance is inferred.

## Paired media guard closure at02:10 UTC

The explicit dry control changes only runtime boot/resolve/start back to legacy
policy2, leaving the exact same checked record10 VH/bank/score and bus2 EONoff;
the linked matrix descriptor is deliberately unselected. This is a comparison
control, not a production fallback. Its ELF is
`9eb5c78b85923ccff055df2d44c6f99eb334d82a08a6633778f32a27a860c3a5`,
build ID `549c7a4861be3366667af63abe2fc5e6f32e1b1a3c05dfaa840e9a68a10ba0c7`.
The narrow control source/linker diff was independently inspected.

One-cue-only packing correctly failed capacity before media emission. The
capacity-safe revision retains the existing four family substitutions at
PS15..18, replaces PS14 with SS10, and explicitly compares all79 other archive
payloads against the verified family baseline (75 also unchanged from original).
It does not falsely claim those four preexisting substitutions are original.
Native executable, other files, CDDA, sector geometry, archive/index binding,
original hook preimages and loader layout are covered by existing exact-source
plan/validate guards. Both outputs reread every saved sector and selected
marker/VH/VB. Neither has been booted as part of this review.

Reviewer additionally extracted FCORE from each saved raw image and independently
proved byte-for-byte equality to its exact reviewed ELF plus the actual640-byte
on-disc archive index; each embedded build ID matches its report. The local pair
is `candidate-stage/media-matrix-v2` and `candidate-stage/media-dry-v1`.
GO for the bounded operator-run local comparison remains in force; actual audio,
stop/baseline restoration and physical/SE/voice observations remain its outcomes.
