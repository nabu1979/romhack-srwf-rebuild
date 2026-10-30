# Isolated DSP2 runtime arithmetic prototype — 2026-10-30 01:39 UTC

Not production; not a source-program certificate, player integration, target audio, or game acceptance. No code outside this fresh probe was changed. Original default admission remains untouched.

`layer_profile_v2.c/.h` are copies of the existing sources plus a prototype `slp2_values_effect`. `test_effect.c` exercises 32,640 attenuation/master pairs: null sidecar and inactive entry each match the original calculator byte-for-byte; effect path preserves pitch/ADSR. Effective pan, minimum TL, invalid entry type, coefficient bound, sidecar count, event identity, and out-of-headroom failures preserve output. Native `cc -std=c99 -Wall -Wextra -Werror` and ASan+UBSan pass; LeakSanitizer required `ASAN_OPTIONS=detect_leaks=0` because environment ptrace prevents LSan (the code allocates no heap).

The fixed pan check is deliberately fail-closed, but this evaluator does NOT establish bound conditions. The source certificate must be independently recomputed and a player/score/control/timing contract must prevent unexpected overlapping notes, external CC, mixer or tempo changes; per-voice minimum TL is insufficient to establish an aggregate bound. Partial native refresh/control-failure behavior must be reviewed before integrating. Prototype expects immutable rows, but no lifetime/binding enforcement is implemented. The sidecar mapping and effect certificate do not exist here. No MIPS test or all-catalog test is claimed.

Additional object-only check: existing Zig freestanding MIPS-I flags compile the prototype and `nm -u` shows no undefined symbols. This is neither a resident link nor opcode audit.

Bound clarification from independent cross-check: the old `gains_at` assumes nominal CC state at onset. Allowing a nominally later note to occur before a preceding CC decrease invalidates the 672 claim at wide jitter; a conservative calculation considering all earlier CC values yields 672 at 0/735/1470 sample widening, but 679936 at 2940/4410 (overbound, not actual saturation). Thus the ±100ms proof must require preserved TOTAL score event order (notes and controls) and no outside event injection. The maximum gate + release + two-sided 100ms widening must also be explicitly certified less than a loop, rather than checking release alone. The serialized layer-clock decoder dispatches its `next` note/control in wire order, but complete game integration, callers, source ordering, and measured timing remain unverified.

## Isolated player extension, 01:46 UTC

`lfo_player.c/.h` are fresh isolated copies. New opt-in bind checks policy, structural region count, and row domains before scanning/binding; legacy bind leaves sidecar null. `control` copies prospective profile state and validates all applicable effect rows among live and retained-tail notes before committing control and running the pre-existing ordinary refresh. Synthetic test puts a compatible live row before an incompatible tail row; the rejected CC leaves channel state, shadow, records and dirty flags unchanged, then cancel retires owned live/tails. Legacy rebind clears sidecar and stale refresh fails. The invalid sidecar count tests use an unreadable pointer to prove count/profile refusal occurs before dereference. Existing player fixture passes under ASan/UBSan; five common-player golden legacy scenarios match unchanged under ASan/UBSan. LeakSanitizer disabled due ptrace limitation. MIPS-I objects compile; the new profile object has no undefined symbols and player undefined symbols are existing functions, no 64-bit helpers. No production or media integration claimed. Full all65 legacy host differential is in progress, not yet passed.

The amplitude fixed-point check is only CC7, CC11 and combined volume; it is not proof of all program/pan/bend channel state. Fixed-region pan and source routing/ordered stream must be authenticated separately, and sidecar data must remain immutable for its full binding lifetime. Prevalidation of effect rows is not a generic transaction rollback; native failures still follow existing generation-local cancellation/ownership rules. Per-row checks alone cannot certify aggregate DSP bounds.

## Resident/certificate link fixture, 01:59 UTC

Independent reviewer found and we fixed a count-before-row-scan OOB. Revised runtime is independently reviewed at code level; not live/game approval. `resident-probe` preserves legacy entry ABI and adds explicit policy3 association with immutable range checks, bounded 256-total-row field snapshots, identity checks, policy-specific selected lookup, and effect-only start. Synthetic policy and tamper tests pass ASan/UBSan. Two full all65 modes using current reconstructed runtime plus this resident seam exactly match the saved nominal host outputs byte-for-byte; original source/cache identities rechecked.

Certificate owner generated and tests a 23-row fixed-F certificate. `test_record10.c` checks that sidecar with the actual locked profile and first + five steady score streams: 11772 notes, 320 active effect-layer notes and 6036 controls pass, inactive entries equal legacy; not a tail, timing, game or audio test.

`../candidate-stage/stage_record.py` regenerates certificate, validates routes and produces a PRIVATE VAB candidate with 3948 first/steady note matches, unchanged 106800-byte ADPCM bank, wet matrix represented with EON off (not dry) and existing bus1 retained. It leaves canonical cache and default admission untouched. Both stage and link orchestration explicitly refuse -O due upstream verifier assertions; the checker itself uses explicit conditions and passes -O tests.

`../candidate-stage/link-v3` is a private ELF-only six-record fixture, not a disc/media build. Certificate-emitted record10 sidecar is linked to exact generated per-song association; ELF readback checks header, all 23 fields, all six song pointers, policy, immutable spans and correct entry address. Forty MIPS-I object opcode scans, no unresolved symbols, 446464/530160-byte scoped loader capacity, 83696-byte margin. This does not execute in the original game or prove loader VH identity, physical clock, mixed-output headroom, SE/voice coexistence, or sound quality. No physical tail-idle or safe sample-bank unload claim follows from logical cancellation tests. Source/timing/injection contract and certificate-to-staged-VH loader association need whole-chain review before media/audio.

## Timing-contract revision pending, 02:00 UTC

Whole-chain independent review found that the ±4410-sample/global-timeline contract must cover all score note/controller/program/bend dispatches and derived KOFF, not merely event ordering and note endpoints; otherwise a later CC can accelerate into an existing release tail from outside the bound's future-control window. The certificate owner is strengthening the explicit required contract and regenerating tests. Therefore previously generated link-v1/v2/v3 certificate/build identities are superseded and are NOT a final candidate. Link builder now includes all modified/locally included headers, checker and staging/link scripts, family generator and source lock identity in its build seed; rerun only after the revised checker is stable. This requirement does not establish the physical timing contract.

## Final source-domain certificate / effect-selected host test, 02:04 UTC

Certificate `5e686c1aa8e97bdf7fda588d9e2a2ee85f6ee39ce206fd9ce7ebba23b29e6843` explicitly states all bounded dispatches and 44100Hz ORIGINAL SCSP/EG+score sample domain; it is not a physical target-clock certificate. `../candidate-stage/link-v6` rebinds this certificate to build `4b948f7f207989f1f05b71549a7fc8c5560b48561174fffa0314b7680fb58b2f`, ELF `9f5bd0b4370afa16664cfdc8c5f50c24b6f78341b456c9f4da78eac794d41e62`, with unchanged staged VH `1e08b546ac4c2432bcc2c3e539e2a72b1a1ba403529ac75ae76e0fe6a2f0817f`. Exact 23-row/header/song-association/immutable-range/entry readbacks, 29 EON mode-byte checks, all MIPS opcodes and 446464/530160 bytes pass.

The effect-selected host differential at `resident-probe/record10-catalog-test-v3` compiles the actual link-v6 generated descriptor/sidecar and checked profile/score, uses policy3 and asserts old start refuses, verifies selected sidecar pointer, runs both callback modes across first + steady traversal with pause/resume and stop: 3952 native onsets, 72782 source steps, and matching event/native/value/state hashes. Fake allocator/nominal clock; no SPU, audio, physical timing, formal cue identity, or physical release completion claim.

Fresh 65-record unchanged-control VAB rebuild under `../../../effect-diagnostic/generated-dsp2-control` reproduced all 51 canonical VH hashes and all 13 bus4 diagnostic pairs exactly; default record10 remains refused. Final diagnostic media must independently bind the ACTUALLY loaded VH and sample bank to the staged hashes; build ID alone is not runtime authentication of external VAB. Independent whole-chain review is underway before any media/audio work.

## Private diagnostic media, 02:14 UTC

Following independent whole-chain GO for a conditional local diagnostic, both
explicitly labeled matrix/dry media were produced in `../candidate-stage/`.
The exact original one-slot layout correctly failed capacity; the successful
layout retains prior family substitutions PS15–18 and changes PS14 to record10.
Each saved 536406528-byte BIN was reread in full and independently confirms its
selected marker + exact VH/VB, all 79 other archive payloads matching the prior
family baseline, other original files/CDDA unchanged, loader preimage/sector
validation and 43 sectors free within the original BGM extent. SHA256s: matrix
`dc4566d17bbd74b208c40106f576d352b2cd3f644bb75b792969cfcacf7647b9`, dry
`3eacaac41b9f5afa2330a9fdd96eef2338a7970a7b0d340af8f182faa4c3b2c9`.
Pairwise full-sector comparison finds differences only in 5 resident and 2
wrapper sectors, never BGM/CDDA. Exact saved wrappers/bound residents each pass
19 loader instruction tests with BIOS/CRC/native-init stubbed; full linked-init
synthetic VM executions remain in progress. `GUI_HANDOFF.md` is prepared but GUI
ownership remains root's and no emulator boot or audio result has occurred.

Both exact saved/bound diagnostic residents subsequently passed `srwf_psf_init`
in the synthetic MIPS-I VM: matrix 74356815 / dry 74353125 instructions, return
1 and no load hazards. This is init-only, not an emulator/audio/hardware pass.

SoundSelect UI Stop follow-up: two matrix attempts showed bound1 and advancing
source steps, but inspection of the ACTUAL linked common_entry.c and
native_voice_fade.c shows the UI's original type5 command is a 0x20 volume ramp
that this runtime services at the ordinary tail. Thus continued bound/score
alone does not establish Stop failure. The GUI owner is verifying fade-to-zero,
audible silence, normal restart/switch/Close and bounded original gate/context
state during the dry test; do not claim immediate unbind as a UI requirement.
The earlier warning about flag0x20 admission was incorrect because it examined
the old native voice source; linked `native_voice_fade.c` explicitly allows it.
