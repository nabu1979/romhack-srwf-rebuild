# Codex recovery and Preview08 investigation — 2026-10-31

This is a work record, not a repair or acceptance report. The distribution
baseline is Preview08, not a build claimed to come from the saved source.

## Identity and recovered inputs

- Repository checkout: `443f9b0` (handoff); the source checkpoint `f7503ed`
  is not a proven Preview08 source match.
- The four Drive parts were downloaded and concatenated in manifest order.
  The resulting 327,087,748-byte CHD has SHA-256
  `7321679d732d6ba51f4dd45abe125f18a466ab5c6e68e7805bf160a34c562d29`.
  This independently confirms the previously recorded joined hash.
- Preview08's ISO directory identifies `FCORE.BIN` (608,256 bytes, SHA-256
  `f9a51778a7c4604a4ca8d199dde5b071a4ab72d04f199cae6600317ed99a3011`)
  and `SRWFMOD.EXE` (38,912 bytes, SHA-256
  `addfe735eb83fa338b69d86bacf086af7b904ae59294a1cd6f15856e8954d0c1`).
  Neither hash was found in the checked-out repository. `SYSTEM.CNF` boots
  the wrapper. The original `SLPS_017.27` remains byte-identical; the Preview08
  `BGM.BIN` is 13,102,252 bytes and SHA-256
  `180b3a6715dd888397b804967b1e0b5423c9249b102eb5745ab07ff117179665`.
  These component identities do not supply a matching link map or source.
- The PS and SS originals were recovered from their Drive byte-split ZIPs;
  ZIP CRC checks passed. Their CHD SHA-256 values matched the existing manifest:
  PS `4ec1cda36f4ae69394ca8e6a54ac759737bc059dd4d3432524afdc7caeda2937`,
  SS `221f113e260f0ef443184461d2b6f65255dd92f88c809af55ce3423b71f25e6b`.
  Both raw images and the four required extracted PS/SS files also matched
  the identities in `profiles/local-build.json`.

## Source recovery

The hash-checked 33 -> 106 -> family -> effect -> fixed1760/RR0 source restore
completed, ending with 863 restored paths. The fixed checkpoint's restore,
focused host, and merged source/host tests passed, including its sanitized host
variants; leak sanitizer was not run. These tests are not gameplay or audio.

Using the verified SS originals, Python 3.12.14 and NumPy 2.3.5, the frozen
**new candidate** recovery passed: all 1,186 final record files matched
authority `2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab`.
The historical converter returned its documented whole-record mismatch; the
recovery runner handled only that known boundary, canonicalized 51 report
orderings and independently verified the final authority. This is not recovery
of the missing old unpublished set or Preview08's later 54-file package.

Zig 0.16.0 was checked against binary SHA-256
`2317bbb91798556d9d0f38aabdac23db83f0979b25f767259ae474546724087c`.
The saved native replay built full65, compact31 and compact32 with the recorded
resident identities and 31 generic objects matching full65. This does not prove
that any of those cores is Preview08, or that they pass the game or sound test.

### Seven Preview08 sample identities recovered

The verified original executable's Sound Test routing tables identify the
logical and archive entries below. Comparing each changed Preview08 archive
extent's sample bytes to all available regenerated candidate sample files
yielded exactly the listed match in each case:

| Sound Test No. | Logical ID | PS archive entry | Matching candidate sample |
| --- | ---: | ---: | ---: |
| 8 | 6 | 6 | record 6 |
| 15 | 8 | 8 | record 8 |
| 16 | 7 | 7 | record 7 |
| 17 | 17 | 17 | record 17 |
| 19 | 15 | 15 | record 15 |
| 47 | 47 | 43 | record 47 |
| 53 | 58 | 54 | record 58 |

The full sample byte strings and staged bank headers matched. Repacking the
verified original PS archive with these seven mappings, the regenerated banks,
and the saved 4-byte-alignment repacker yielded **all 13,102,252 bytes of the
Preview08 BGM.BIN exactly**, SHA-256
`180b3a6715dd888397b804967b1e0b5423c9249b102eb5745ab07ff117179665`.
That includes its index and each unchanged original entry. The BGM archive's
small SEQ marker is a dispatch marker; equality does not prove the resident
score streams, profiles, runtime core or build settings match. Nor does it
independently prove the original song titles.

The reproducible component reconstruction entry point is
[`reconstruct_preview08_seven.py`](../tools/reconstruct_preview08_seven.py).
It verifies the regenerated archive and links the older family driver against
the seven identified records. Its unbound 557,056-byte core has SHA-256
`fe7f117e74490903205d76f507ae48d3eeff20329881e2323ab7336e2717a564`;
after binding the index it is
`80fac2044adaecd9c73f5c68be958cf4b805091e0ae0b87eba34e3ad26d6e1fe`.
Both differ from Preview08's 608,256-byte bound core. The selected source has
19 native scalar hooks; it must not be represented as the later RR0/MAIN-pump
implementation or as a fix. The build was repeated independently with identical
component hashes.

An internal diagnostic BIN assembled from this distinct core and the verified
original raw image has SHA-256
`8b81e8af7ab3ff85a33cb8bafc339ef41d6fbb5d2b71dc0ed56dcea759f84430`.
Its planned sectors were validated and the entire emitted image was reread
against the plan. The exact wrapper/payload passed the inherited 19-case loader
instruction model, with BIOS I/O, CRC and native init stubbed. That is not a
gameplay test. The diagnostic is private, not a new distribution or fix.

## Initial bounded Preview08 observation

One exploratory run used normal DuckStation Linux `0.1-12442-gdd4a0eb77`,
the verified Preview08 CHD, SCPH7000 BIOS SHA-256
`e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`,
8 MiB RAM and CPU overclock disabled (100%). It used software graphics and a
Null audio backend in Xvfb; Fast Boot was enabled for the initial launch, and
the attract demo occurred before entering the title menu. No savestate was
loaded. The host logged missed CD sectors during this run.

No.8 was selected and Play requested; then No.15 was selected and Play
requested once. At about 44 seconds after the No.15 request the cursor moved
from Play to Stop on a Right input, so this run did not demonstrate a frozen UI.
An approximately 21-second internal audio capture after this interval had
nonzero samples (mean -18.5 dBFS, peak -2.1 dBFS), but neither its tune nor
successful No.8/15 binding has been independently established. Therefore this
is neither a verified successful custom-to-custom transition nor a refutation
of the user's report. The screenshot and private capture are local working
evidence, not source or a user-facing deliverable.

A second exploratory run used the emulator's Restart Game action, then normal
title/options navigation. No.15 Play was requested at 03:25:07 UTC, followed
by No.16 Play at 03:25:35 UTC. At 03:26:18 a Right input moved the highlight
from Play to Stop. Internal audio was captured continuously across the requests;
it contains nonzero audio before and after the second request. A further restart
and standalone No.16 Play produced an independent reference capture. After
decoding both captures to mono 11,025 Hz, four 3-second reference windows at
30, 35, 40 and 45 seconds matched consecutive post-switch windows at 48.974,
53.974, 58.974 and 63.974 seconds with normalized waveform correlations of
0.858, 0.953, 0.937 and 0.859 respectively. The strongest pre-switch matches
for those same windows were at most 0.189. This supports actual transition to
the audio produced by the standalone No.16 request in this one trial, not merely
continued No.15 audio. It does not establish source-song fidelity or observe
custom-session/bank state. Both later runs were emulator restarts, not
independently documented cold process launches. Video and audio settings
differed from the user's Android setup; the user's observations remain valid and
their exact wait durations and actions are not known here.

No diagnosis follows from old media05 counter addresses without demonstrating
that the Preview08 map matches. Preserve the user's reports and distinguish
guest progress, queue/bank state, and actual audio on a properly instrumented
target. The `54-file` later source package and matching Preview08 build manifest
and map remain unlocated; finding them is still the preferred repair route.
The user reported no other known location for that source package. Continue
from the recovered source as a separately identified reconstruction.
Until then, treat any source-built medium as a separately named reconstruction.
Do not distribute it as Preview08 or as a fix without the transition matrix,
timings, and separate fidelity checks described in `CODEX_HANDOFF.md`.

The later saved diagnostic implementation was also linked against the seven
recovered records, with explicit run ID 1, using
[`reconstruct_preview08_probe.py`](../tools/reconstruct_preview08_probe.py).
Its unbound core is 608,256 bytes, SHA-256
`b934925e0898380ced48b1f2edb8bc1b6a5103fe8229b82b7b69d74189204fae`.
After binding the recovered index, SHA-256 is
`97a8f568d05d4303a74dea28aa086b33b57a1a053f199f15f6b6eb2fc5ea1fa4`;
it does not match Preview08. All 35 planned native hook addresses and original
preimages match the ordered Preview08 wrapper entries, but only three
replacement words match; relocated targets and other differences remain.
An independently repeated build produced the same unbound core hash.

The unmodified historical converter initially rejected the regenerated
candidate's path-specific descriptor references. A bounded in-memory adapter
checked the old and restored record-9 inputs byte for byte and changed exactly
four descriptor path strings before invoking the original conversion. The
canonical candidate and saved scripts were not edited; the adapter is part of
the reproducible entry point. Inherited `compact9` and single-record labels in
historical reports do not describe this seven-record build.

The later-core private BIN was sector-planned, independently validated and
fully reread, SHA-256
`fd17d78cdd3988cf913c7b228b5a5ab8f40cc1b5dba40b9678d30522a8fd175c`.
Its bound core and exact wrapper passed the inherited 19-case loader instruction
model with BIOS, CRC and native init stubbed. It is a diagnostic, not a fix or
a distribution. The current seven-record builders do not yet assemble the
entire final media end to end from a single command.

In one fast-boot/attract-demo run in the same DuckStation/Xvfb environment,
No.8 Play was requested at 04:10:56 UTC and No.15 Play at 04:11:28. At 04:11:45
the new core's own probe showed frame 13917, blocked count 260, current
`generic_pending=0`, and a historical last-blocked frame 13349 with
`generic_pending=2`. At 04:11:56 it showed frame 14503, blocked count still
260, current pending 0, and error count 0; both latest probes had stable even
sequences and the expected phase tag. A later Right input moved the UI from
Play to Stop. The debugger briefly paused the guest for these reads.

Four 3-second windows at 20, 25, 30 and 34 seconds of the Preview08 standalone
No.15-request capture matched the new diagnostic's post-switch audio at
57.381, 62.380, 67.380 and 71.380 seconds, with normalized correlations 0.897,
0.958, 0.936 and 0.939; pre-switch maxima were at most 0.144. This supports
the same No.15-request audio and continued MAIN/UI progress for this one
transition only. No.8's audio, other transition directions, loops, game
coexistence, loading latency, and sound fidelity are not accepted here.

## Preview08 MAIN-hook correspondence

The Preview08 `SRWFMOD.EXE` contains a table of 36 original-EXE preimage,
replacement tuples, including the SetMem8 tuple. Each preimage was checked
against the verified original `SLPS_017.27`. The entries for `0x80054308` and
`0x8005430c` replace the original callback prologue with a jump to `0x80219ff0`
and a delay-slot NOP. At that target, the 264-byte Preview08 core sequence
matches the separately assembled saved `main-pump-03/queue-gate/src/rr0_main_pump.S`
word for word except its three `jal` relocation fields. Those three resolve to
one shared service target, the original callback trampoline, and the same
service target respectively. The saved wrapper branches on the service return
to skip or dispatch the native callback. This establishes the wrapper's
structural correspondence, not the identity of the linked service function,
queue state, counters, full link map, or cause of the user's report. Do not use
the old media05 diagnostic addresses without further binding to this core.

The wrapper's service call resolves to `0x80219970`. Compiling the saved
`native-switch-04/final/src/rr0_main_pump.c` with the pinned Zig and saved
flags yielded 1,652 bytes whose non-relocated instructions all match the
Preview08 core there. The 50 MIPS relocations also preserve their opcode and
register bits; repeated calls to each named external resolve consistently.
This is strong code correspondence, not a complete proof that all linked
callees are identical. The linked HI16/LO16 references identify MAIN counters
at `0x80294710`, `rmp_latest` at `0x8029472c` and `rmp_last_blocked` at
`0x8029476c`. The running guest's service first 16 bytes matched the extracted
Preview08 core before using these addresses. The probe layout and sequence/tag
rules are in the saved `rr0_main_probe.h`; unrelated media05 addresses remain
inapplicable.

An additional fast-boot/attract-demo run used the same environment and a GDB
connection which briefly pauses the guest on connect and resumes it on the last
disconnect. After No.8 Play, a bounded own-counter read at 03:59:36 UTC showed
MAIN frame 14619, blocked count 271, current `generic_pending=0`, and a
historical last-blocked `generic_pending=2` at frame 14141. After No.15 Play at
03:59:50, the 03:59:58 read showed frame 15589, blocked count 368, current
`generic_pending=0`, and last-blocked frame 15515 with `generic_pending=2`.
The next read at 04:00:05 showed frame 15986, blocked count still 368 and
current `generic_pending=0`. Both latest snapshots had even sequence values,
the expected phase tag, native_busy=1, and zero error count. These observations
show a historical block followed by MAIN progress and a cleared pending value
in this particular run. They do not identify the cleared command, establish
the next song's binding, or explain the user's failure. The debugger pauses
also mean this run is not a timing measurement.

## Internal source-built seven-record diagnostic

The private raw BIN identified above was fast-booted in the same Linux
DuckStation/Xvfb setup. After the title/options route, No.8 Play was requested
at 03:48:04 UTC, then No.15 Play at 03:48:35. At 03:49:18 a Right input moved
the highlight from Play to Stop. Audio was captured across the transition.
Four 3-second windows at 20, 25, 30 and 34 seconds in the earlier Preview08
standalone No.15 capture matched the diagnostic post-switch capture at 55.240,
60.241, 65.241 and 69.241 seconds with normalized waveform correlations
0.835, 0.978, 0.990 and 0.974; maxima before the switch were at most 0.156.
Thus this particular diagnostic transition produced the same No.15-request
audio, and the UI remained responsive. No.8's audio and the broader transition
matrix have not been independently verified. This older-core medium has no
identified Preview08 lifecycle fix and is not ready for distribution.

## F-wide work after the user's direction to move forward

The full long-phrase evidence report was freshly regenerated from the verified
PS and SS originals. Its SHA-256 matches the saved report identity
`0ea4bbb571e022157ca67a741dfb422e32071890913111958b00a6162717d399`;
all 454 witnesses were re-audited. The 22 phrase tests and 15 earlier inventory
tests passed after regenerating the deliberately omitted report files. Their
initial runs each had one missing-report error; those errors were not treated
as passes. The evidence has 12 strong/distributed, 19 long-phrase/partial,
14 limited/conflicting, one identical-payload tie and 14 no-distinctive-phrase
PS rows. It is composition evidence, not completed audio or voice coverage.

The `evidence22` diagnostic profile stages the 22 single-best strong or partial
phrase candidates whose SS banks pass the existing admission rule. This is an
internal candidate set, not a declaration that all 22 are formally matched or
sound complete. It includes the seven Preview08 replacements, No.13/record 9
with its separate original-duration RR0 capability, and 14 partial-phrase
candidates. Record 14's fast LFO remains unresolved. The profile is tied to the
regenerated full-report hash and checks every candidate and the 14-record refusal
set before building. Remaining candidates and all refused buses still require
evidence; `evidence22` is not a full-F replacement.

The 22-record unbound core was built twice with the same 1,531,904-byte SHA-256
`6cf48e4453193d519ecf93edff84fc31be61a2785f41483a0b6c4671500945e0`.
The repacked archive is 11,117,152 bytes, leaving 1,325 original BGM sectors;
the core uses 748, leaving 577 sectors in this specific layout calculation.
This says nothing about capacity for a complete F mapping or all 65 descriptors.

[`assemble_f_diagnostic.py`](../tools/assemble_f_diagnostic.py) checks the
candidate, source hashes, mapping, original media, loader contract and sector
plan before emitting a fresh private BIN/CUE and rereading every sector. The
22-candidate diagnostic BIN is SHA-256
`14c38dbe03539b4e021ce65589ad4b75c2702f7de60fd939f315a635c8d76051`.
Its initial loader instruction-model run hit the inherited 2,000,000-instruction
limit on the normal case and failed. With only that finite cap raised to
8,000,000, all 19 cases passed; the normal path used 3,072,202 instructions,
36 scalar hook stores and 160 index stores. BIOS I/O, CRC and native init were
stubbed; this is not a physical timing or game acceptance result.

In the same Linux DuckStation/Xvfb setup (8 MiB, CPU 100%), limited Sound Test
checks on this 22-candidate image observed the following. No.4 bound record 57;
the source-step counter increased from 105898 to 111469, and the final ten
seconds of captured mono audio had RMS 0.1192. No.10 bound record 5 after an
initial busy period; source steps increased from 182413 to 186848 and the final
ten-second RMS was 0.1120. No.13 bound record 9, the original-duration RR0
candidate; steps increased from 319708 to 325454, the MAIN service consumed and
released voices, and the final ten-second RMS was 0.09962. Each observed bound
state had fault zero. Debugger connections briefly paused the guest, so these
are neither timing tests nor verification of a full loop, composition identity,
fidelity, voice coverage, sound-effect coexistence, or arbitrary transitions.

### Isolated bus4 comparisons and 30-candidate media

The restored `effect-diagnostic/effect_diagnostic.py` (SHA-256
`2b8fb2460f5a49ef7bfaf4f02c21f533556408a9247b5f4a352da937ebdd813f`)
regenerated 13 pairs of private comparison banks for live source bus4. The
report SHA-256 is
`fe6ce1b332690acce9514716df9c45ef5fa61ce2e398160bff684fc88c645b3f`.
Its ten routing tests passed. All 51 previously admitted banks remained
byte-identical under both policies; each of the 13 pairs differs only in the
identified native EON mode bytes. Source record 10's live bus2 remains refused.
One comparison policy maps bus4 to the shared native binary effect; the other
removes that bus's effect send as a dry control. Neither reproduces the Saturn
DSP's separate paths, send gains, timing or feedback. No canonical acceptance
or independent audio comparison is implied.

Eight of those 13 bus4 records also have a single-best strong or partial phrase
candidate: PS archive to SS record `18:18, 28:32, 31:35, 36:40, 37:41, 41:45,
45:49, 48:52`. The `effect30-eon` and `effect30-dry` profiles add them to the
22 candidates solely as explicit comparisons, and retain the other six VAB
refusals. Both build and assembly verify the frozen phrase report, paired bank
report and actual bank bytes. The build identity incorporates the effect
profile and report hash. The original executable maps the eight additions as
Sound Test No. 1→PS45→SS49, 24→18→18, 34→31→35, 36→28→32, 38→48→52,
41→36→40, 43→37→41 and 46→41→45; none is yet accepted as a song match.

The unbound resident cores are 2,054,144 bytes and have SHA-256
`abffe101443d046ba20c520d9c7ca5f5b28c21de745155b4972bc6a7be27277f`
(EON) and `9e35a7e9ebddd29bdc99ec2e16afe80563de012285f383f7e02b7e6a9cec3216`
(dry). Their private source-built raw images passed the independent layout
validation and full sector readback, and are identified by SHA-256
`dd76824a88df44cb442d7259e5debcf0c9ab700577bcbc9839b6512e4d2ad9ff`
and `b6f8f33732c67a7d0f278a2d60adfa549e84ba0d29c16b2a730c45c48543174a`.
These 30-candidate media have not been game-booted or compared to SS audio;
they are not distribution artifacts. All other unresolved mappings, bus2,
effect fidelity, missing notes and lifecycle behavior remain open.

The EON medium's actual bound core and wrapper passed 19 cases in
[`test_f_diagnostic_loader.py`](../tools/test_f_diagnostic_loader.py), using
the saved instruction model with the index location adapted to the linked image
and its finite instruction cap raised from two to eight million. The normal
case executed 4,117,354 instructions, 36 hook stores and 160 index stores with
no modelled load hazards. BIOS reads, CRC and native init remain stubs. This
is not a substitute for booting the image or listening to it.

### SoundSelect extension and full resident capacity

The saved `soundselect-extension` planner adds seven neutral PS archive-index
labels after the existing 53 menu entries without altering their table or
order. Its five structural tests passed against the authenticated original
executable. The optional `--soundselect-extension` build compiles this source
inside the private resident and adds its seven authenticated patches. This
only exposes the original cues; it does not determine their Saturn mapping,
and it does not by itself add seven converted songs.

The first assembly correctly refused the extension because 35 existing hooks,
seven extra hooks and the loader's own SetMem hook total 43, above the saved
contract's limit of 40. The separate experimental assembly adapts that one
count to 43 in memory only for the extension, after checking the exact loader
source hash; all hook preimage, ownership, uniqueness and 4,096-byte wrapper
bounds remain enforced. The resulting wrapper uses 3,424 bytes. Independent
layout validation and all-sector readback passed for the private extended image,
SHA-256 `8759741feb157cb7d2e76912895d9168e78809ad803b48054d30583287db27fc`.
The wrapper and bound core passed the 19-case loader instruction model; normal
execution used 4,117,585 instructions, 43 hook stores and 160 index stores,
with the same BIOS/CRC/init stubs. A separate synthetic MIPS model executed the
linked label function for all seven added labels and seven other values,
checking original-label delegation, return values and callee-saved registers.
Original label rendering was stubbed. GUI navigation, bounds, actual title
appearance, cue requests and audio have not been validated on this image.
The attempt to start a separate sandboxed X server for this further GUI check
failed because the environment could not create its local listening socket.

A separate full65 later-source capacity probe linked all 65 descriptor
registrations, with the original 14 VAB refusals intact, into 4,069,376 bytes
(SHA-256 `3df4b3cfe9e65bda1dc3ca1ab6d91523fb00ea8d2f2b92fc54566a7f535723df`).
That leaves 124,928 bytes within the loader's 4 MiB resident limit. This is a
link/size observation: it does not establish a complete archive layout, mapped
tracks, successful startup, timing or fidelity.

For example, the 30-candidate archive occupies 10,081,992 bytes and frees 1,831
sectors relative to the original archive. Its 2,054,144-byte core occupies
1,003 sectors, leaving 828 in that particular authenticated tail extent. The
full65 probe would occupy 1,987 sectors, so substituting it unchanged into this
30-candidate layout would be short by 156 sectors. Additional replacements may
free space, but a full mapping and a separately validated disc layout are needed;
the high-RAM size result is not a full-disc feasibility proof.

### Two more phrase candidates and one short multi-channel candidate

The regenerated report also offers PS20→SS20 and PS47→SS51. Both are the
single best in the strict and octave-tolerant analyses; strict results are
limited, whereas octave-tolerant evidence rates the former strong/distributed
and the latter a partial long-phrase shortlist. The `octave32-eon` profile
checks those specific report facts before adding them. These are candidates,
not title identifications. The verified original executable routes them from
Sound Test No.23 and No.51. The private extended-menu medium passed full-sector
readback and has SHA-256
`cf69966fd971276795bd2f12e09252471f626696053f1d9f58dbf9de7b76ea1b`.

PS52→SS56 is a separate short candidate: strict and octave-tolerant best
indices agree; the strict witness covers 46 of 74 PS notes across three
channels and 96% of the PS time span. Both analyses still classify it as
limited. The `short33-eon` profile checks those coverage facts and preserves
that qualification. The original Sound Test routes No.52 to PS52. Its private
extended-menu medium passed full-sector readback and has SHA-256
`d7dea9604692d3b489fbb5016ad78ae9515106ad56594394e692038736ec50ef`.
Both linked menu hooks passed 14 cases in the synthetic MIPS label model.
Both actual wrappers and bound cores passed the 19-case loader model with
BIOS/CRC/init stubbed: the normal path executed 4,306,127 and 4,318,415
instructions respectively, with 43 scalar stores, 160 index stores and no
modelled load hazards. The 33-candidate unbound core was rebuilt independently
with identical SHA-256
`c27b7d4025543e8d09167642da9a1fb95d8d5948944aff749f863f990e073013`.
The paired effect report was also independently regenerated with the same
hash. Neither medium has been booted, audio-compared or distributed.

For this local workspace, the restored source and private diagnostic inputs
are under `/workspace/scratch/restored-rr0`; the latest medium and reports are
under `srwf-recovery/private/short33-media`, and its resident and hook plan are
under `srwf-recovery/private/short33-build`. The verified phrase report is
`/workspace/scratch/f-phrase-20261031/PHRASE_EVIDENCE.json`. Scratch is not the
GitHub repository or a delivery. Do not commit game-derived files. The local
repository changes contain only authored tools and this recovery record.

An important layout detail is that replacing one more entry need not free
space: the 32-candidate archive uses 9,798,156 bytes, and the 33-candidate
archive grows to 9,826,320 bytes. Relative to the authenticated original,
their available tail extents are 1,969 and 1,955 sectors, respectively. The
existing full65 capacity-probe core alone would exceed those extents by 18 and
32 sectors; this is before any future changes to its menu integration or the
remaining archive mapping. A complete layout must be calculated rather than
assuming each additional replacement releases space.

The older `preview7` and `evidence22` diagnostic profiles inherit the saved
builder's same embedded catalog identity despite their different record sets.
Their actual core hashes and media loader CRCs differ; use those hashes and the
explicit profile/mapping in their reports, not the inherited ID alone. The
new effect and SoundSelect profiles include the profile and effect/extension
identities in their embedded build ID.

## Further source research and 38-candidate diagnostic

[`analyze_f_short_phrases.py`](../tools/analyze_f_short_phrases.py) reuses the
hash-verified original parsers and searches unresolved PS records plus seven
Preview08 positive controls against all 65 SS registrations. It lowers the
seed to eight consecutive notes and four pitch classes, while retaining the
strict semitone/affine-rhythm rules. The result is research evidence only;
short matches are more vulnerable to common phrases than the earlier 12-note
study. It re-audits 278 actual witnesses, records all candidate pairs and
checks that all seven Preview08 controls remain detectable.

One negative control reverses pitches within each PS channel while retaining
onset times. For PS19, 23, 26, 29 and 32, a second control shuffles each
channel's pitches 20 times and searches all SS records. Those five cases were
chosen after inspecting the shorter-match results. The largest shuffled
coherent scores were 0, 0, 0, 0 and 9 notes, respectively; actual best scores
were 104, 76, 94, 106 and 80. These controls do not constitute calibrated
probabilities or independent title identifications. The exact report was
regenerated byte-for-byte; its SHA-256 is
`5764196cb8ee226ee70c9b7a7dba3acbddea7dceda73b566f46b8cfb3be9fa76`.

The separate `short38-eon` diagnostic adds candidate PS19→SS19, PS23→SS23,
PS26→SS26, PS29→SS33 and PS32→SS36. The original Sound Test routes these as
No.22, 29, 31, 25 and 37, respectively. PS29 has equal-scoring SS33/60 results
whose source payloads are byte-identical; the build checks the generated score,
sample, staged bank and normalized profile equality and chooses 33 only as a
diagnostic representative. Their original caller/bank semantics are not
resolved. SS23 uses the explicit experimental bus4 EON policy, not canonical
effect admission. Five other SS VAB refusals remain unchanged.

The private extended-menu 38-candidate image passed all-sector readback,
SHA-256 `329ea199d40f26c1ef07df2af15d598aa9baa2a9d61ee55224772c9237148282`.
The linked menu hook passed 14 synthetic MIPS cases, and the bound core/wrapper
passed the 19-case loader instruction model with BIOS, CRC and native init
stubbed; the normal path used 5,146,353 instructions and 43 hook stores. The
unbound core was independently rebuilt with identical SHA-256
`e76266f1ac197689bb138a984a2120d9117f3991ac8c7b447b63815ba51f04a9`.
The archive frees 2,324 sectors relative to the original, while the separate
full65 core occupies 1,987 sectors. This arithmetic is not a full65 media
plan or a boot, timing, song-identity or audio test. The 38-candidate medium
has not been booted or distributed.

## Source-gate pressure screen

[`analyze_f_voice_pressure.py`](../tools/analyze_f_voice_pressure.py) counts
planned source-layer gates by score tick for the authenticated 65-record
candidate. It explicitly reports both start-before-end and end-before-start
ordering on the same tick. It does not model actual SPU voice allocation,
sample ends, release tails, source stealing, sound effects or dialogue; first
traversal and loop are examined separately. Consequently a high count is a
test priority, not proof of an audible drop. Its first synthetic test run
exposed that the initial counter also counted end-only boundaries; the metric
was corrected to count onset ticks and all four boundary tests then passed.

Among the 38 candidates, SS22 reaches 25 overlapping planned gates in its
first traversal under both boundary orders. SS36 reaches 23 or 26 depending on
the boundary order; SS23, 26, 39 and 40 reach 24. Preview08 record8 reaches
23 or 24. These rows warrant real runtime/SE coexistence measurements; the
same-tick ambiguity and missing tails prevent inferring the user's issue.
Preview08 record58 has 33 planned silent events in its loop. Their source-note
objects retain parser metadata from the first traversal, but loop planning
actually carries channel 9's final program 0; original-driver loop-handler
analysis supports program carry. No evidence yet establishes those events as
incorrectly omitted, so they are not labelled a bug or patched.

The subsequent [`audit_f_silent_notes.py`](../tools/audit_f_silent_notes.py)
reconstructed effective program state in event order and checked all 65
authenticated candidate records against the original SS tone-bank regions.
All planned audible layers matched their effective source program and regions;
all silent events had no matching region, and their emitted silent-timer
sidecars matched the plan. There were eight silent events on first traversals
and 38 in loops. The parser's stored program metadata differed from effective
carried state for 33 loop events, all in record58; this is a metadata ambiguity,
not evidence those notes should sound. Three synthetic tests verify carry,
incorrect silence and incorrect sidecar rejection. The private report has
SHA-256 `6e038d10346700772921e936349e16520c26d8cd03c83e453c77e3bd38b81753`.
This static audit does not establish what the delivered Preview08 core does,
or rule out missing notes, voice stealing, effects or timing during playback.

The current `tools/ss_layer_plan.py` now records the effective carried program
for silent notes, instead of copying the source parser's first-traversal
metadata. A source differential rebuilt all 65 first/loop plans from the
verified SS data and found precisely 33 program-field changes: record58 loop,
from parser value 5 to effective value 0. Every other plan field matched.
The private differential report SHA-256 is
`602aa249bb6c1c743a0c63f98033474238db8e0ebe79973f73f4c2e064739703`.
Twenty-nine unit tests passed, including a synthetic loop-carry case and a
check that silent-note program metadata is not emitted in silent-timer output.
Frozen reconstruction inputs and distributed media were not rewritten. This
fix corrects diagnostics and future source-plan metadata; it does not restore
an audible note or resolve the user's reported audio issue.

## User-facing 22-candidate audition ZIP

After the limited actual DuckStation tests documented above, the separately
reconstructed `evidence22` medium was packaged as an explicitly unfinished
audition, distinct from Preview08. This is not the unbooted 38-candidate
medium and does not claim to fix the reported freeze. Its 22 archive entries
include one that is not accessible through the original 53-entry Sound Test;
21 displayed Sound Test numbers and all relevant limits are listed in the
included Japanese readme.

The local user-facing file is
`/workspace/artifacts/SRWF_F_SS_REBUILD22_TRIAL01.zip` (326,682,220 bytes),
SHA-256 `ac5ed0a732b98d0c16cda1465bbb9e0806a910f8f88275d054b3252b3c591382`.
Its single CHD is SHA-256
`f688877702105947845e3c026eec8e2d487c06d5a3739a06c22a881d02423e8a`.
MAME chdman 0.276 verified the CHD's raw and overall SHA-1; re-extraction
recovered the exact original diagnostic BIN SHA-256
`14c38dbe03539b4e021ce65589ad4b75c2702f7de60fd939f315a635c8d76051`
and identical track/index geometry. Both Python's ZIP CRC check and `unzip -t`
passed. The ZIP uses the standard stored method, needs no multipart joining,
and contains the CHD, a UTF-8 Japanese readme and CHD SHA-256 text.

The user could not download the workspace file and requested that future file
exchanges use Google Drive. The Drive connector rejected the single ZIP because
it exceeds its 100 MiB per-file limit. A standard four-volume split ZIP was
therefore uploaded to the existing private `SRWF / agent-work` folder, together
with a Japanese extraction guide. Drive file IDs, local hashes, size checks and
remaining verification limits are in
[`rebuild22-trial01-drive.json`](../manifests/rebuild22-trial01-drive.json).
Libarchive read the four local volumes in order and reproduced the CHD hash;
Info-ZIP's `zip -s 0` produced a truncated output and must not be used for
verification. Direct Android extraction and post-upload full-byte hashes have
not been tested. Do not confuse the local single ZIP with the final `.zip`
volume of the split ZIP, despite their identical names.

## No.10 feedback: bounded source/reference comparison

The user reports that on No.10 (THE WINNER), an entire pitch range or voice
may be absent or very quiet and the result sounds substantially different.
This is a general balance observation, not a claim tied to a timestamp. The
delivered evidence22 image routes PS archive5 to SS record5. Its candidate
plan contains 1,741 first-traversal layer events and no no-region silent
events; all 3,363 first-plus-loop planned events passed staged-bank note checks.
These structural facts do not exclude runtime drops or quiet/masked voices.

For an initial comparison, the fixed SSF source at commit `a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`
was freshly rebuilt locally. 135 regular Git blobs and one symlink matched the
saved manifest; three large unrelated video font files could not be recovered
through the connector and were explicitly excluded from that source check.
The fixed sound core `scsp.inc` and authored harness source matched their
previously pinned hashes. The resulting fresh harness binary SHA-256 is
`ffe99cecbddcbb59e2d1afb0328d7ee103bae0a7802cfc8cdebf0508bfcd54bd`;
it is not claimed byte-identical to the historical binary. The untouched SS
record5, driver and original executable produced a 30-second isolated-driver
reference with the reconstructed bank0 mixer and no SE bank. Its start plan
contains 614 positive register barriers; the queue, DSP busy and four loaded
flags were verified. This remains an isolated emulator reference, not full
Saturn gameplay or hardware.

[`analyze_f_no10_audio.py`](../tools/analyze_f_no10_audio.py) aligns one
10-second interval from that reference to the actual earlier evidence22
DuckStation AAC capture by a single 20 ms-step offset, using the existing
envelope/chroma protocol. The best offset is 37.14 seconds in the capture;
envelope correlation is 0.948 and chroma cosine 0.909. No time warp or gain
normalization is applied. Raw PS-to-SS band RMS differences are approximately
-1.76 dB at 0–200 Hz, -4.86 dB at 200–1000 Hz, -6.69 dB at 1–3 kHz,
-5.45 dB at 3–8 kHz and -10.73 dB at 8–16 kHz. Overall RMS is 0.0843 vs
0.1144, approximately -2.66 dB. Thus the 8–16 kHz band is about 8.1 dB lower
relative to the overall level in this window. An AAC control made from the SS
reference at a similar 126 kbps changed these band RMS values by at most
0.06 dB. The control does not replicate every DuckStation encoder setting.

The measurement supports investigating a high-frequency balance difference,
but frequency bands include harmonics and do not identify an absent high note
or instrument. Mixer/DSP settings, different capture gain, codec settings,
phase and allocator behavior remain confounders; it covers one mixed interval
and is not a fix or a subjective fidelity judgement. The private comparison
report SHA-256 is
`4213a6162096b309cf8c68fafb8cd9f5130d0c736bd212f9899dfc2432e43839`.
Source media, generated references and audio captures remain private.

## User confirmation and intermittent fade noise

The user confirmed that the No.10 high-frequency balance description is
consistent with what they hear. They additionally report that choosing another
song without stopping the current one can produce an intermittent unusual
sound during the fade-out. No particular transition or exact sound character
was specified. The currently distributed evidence22 trial is the working
interpretation; the user's report is not proof of a specific code path or of
the earlier Preview08 freeze having the same cause.

An existing 44.1 kHz stereo AAC capture of the evidence22 No.4→No.10 request
was reviewed as a bounded signal check. Its decoded PCM WAV SHA-256 is
`73b9498acbaebeedf3422081ff5fa2a25c077fee99c5555cfe06311952845f8b`.
The request was made around 30 seconds
into that recording. Its half-second overall RMS changed from approximately
0.0451 at 30.0 s to 0.0156 at 30.5 s, 0.0023 at 31.0 s and 0.0006 at
31.5 s; No.10 aligns from approximately 37.14 s. These figures only show the
observed fade and subsequent silence/loading interval in this one capture.
They do not establish whether the intermittent noise occurred or was audible.
The saved source services the original native ramp and mirrors its volume to
the custom player, but fade, voice ownership, pending register writes and VAB
retirement still require actual transition-specific investigation. Do not
declare a fade fix or attribute this report to any one mechanism yet.

## User-provided F22 freeze state

The user supplied `SRWFMODEXE_2.sav` (SHA-256
`63d014e8c98dfc75474cdea85e096096da0e273382a52af1417fa2abac8b3319`)
after a song-switch freeze. It is a DuckStation version-82 save state with
8 MiB RAM. Its title identifies `SRWF_F_SS_REBUILD22_TRIAL01`; five separate
4 KiB resident-code windows match the actual evidence22 bound core, rather
than Preview08. The state screenshot shows Sound Test No.22 selected. Do not
publish the state, screenshot, RAM or original assets.

[`inspect_f22_freeze_state.py`](../tools/inspect_f22_freeze_state.py) verifies
the exact state, exact candidate and original executable, decompresses locally,
checks the RAM and core, and emits bounded diagnostic fields only. It finds
the custom player bound to SS record13, zero player/trial fault, native BGM
state `0x81`, three queued commands `0x01000000`, `0x02000000`, `0x03005858`,
and load stage 1. The native load handle is slot2, whose state is `0x87`.
Slot2's archive offset `0x301800` is the 2,048-byte-aligned start of PS
archive entry19 (`0x301e58`), the original unconverted Sound Test No.22 cue.
The old RR0 record9 status is unbound; do not treat that stale sidecar as the
currently bound record13. Native busy is 1 and generic deferred-bank pending is
0 in the latest MAIN probe. MAIN's last-blocked frame 16671 predates its latest
frame 18526 by 1855 frames; counters are historical snapshots and do not by
themselves show what advanced after the user saved this state.

The original game's load-stage path at `0x8005452c` calls `0x80059b38`; a
bounded MIPS instruction model using the actual original code, state handle 2
and slot state `0x87` returns `0xffffffff` in 18 instructions without modeled
load hazards, so the caller retains its load wait at this snapshot. CPU cause
is an interrupt with EPC `0x80102abc`; an isolated interrupt-time PC is not a
proof of a permanent loop. The snapshot narrows the observed wait to the native
file-load completion path. It does not establish why slot2 is in `0x87`, whether
it would remain there, or whether a particular custom hook caused it. Original
CD/file handling, its callback and subsequent progress must be investigated;
do not claim a fix from this snapshot alone.

The slot's destination is `0x801c0000` with a 96-sector buffer. Comparing it
to the independently verified F22 image's expected sectors at LBA2869 gives
65 same-position sector matches out of 96; the remainder differs. A bounded
search found that some later buffer sectors match earlier disc LBAs, consistent
with retained prior data or an incomplete transfer. A frozen snapshot cannot
establish whether the other differences are bad reads, in-flight transfers,
intentional writes or stale data. No raw buffer bytes are exported in the
diagnostic report, and this observation is not a corruption diagnosis.
The comparison uses our locally verified F22 image. The user's Android CHD
bytes have not themselves been hashed or read back; the state filename and
matching code windows are not a full-disc identity proof.

The native read worker has a timeout and a retry path. In the snapshot the
native frame counter is 29433 and the read's recorded start is 28276, a
difference of 1157 frames. The worker's `0x87` jump-table entry is
`0x800594d0` (the similar `0x80059264` case is for `0x88`). A bounded model
executes the original `0x80106858` instructions against a private copy of the
snapshot. It explicitly stubs the three called helpers, including the frame
counter and their side effects: at the captured frame and at a synthetic
advance of 43 frames it returns 96; at an advance of 44 it returns `-1`.
The strict timeout comparison explains this one-frame distinction. In a
separate bounded model of the `0x87` worker, an explicitly stubbed 96 leaves
the slot at `0x87` with counter 2, whereas a stubbed `-1` changes it to `0x82`
and counter 3. The next `0x82` dispatch changes it to `0x83`. This establishes
the code's conditional response, not that time advanced in the supplied state,
that the read retried successfully, or that an unlimited retry loop exists.
The model and counterfactual cases are included in the bounded inspector; it
does not publish state or game bytes. Actual read callbacks and why the saved
operation had not completed remain unverified.

The state was subsequently resumed in the standard PC DuckStation build
`0.1-12442-gdd4a0eb77`, with 8 MiB RAM and CPU overclock disabled. The
original state's Android content URI was unavailable; DuckStation displayed a
warning and continued using the already-booted local F22 CHD. This was the
actual delivery CHD, verified as SHA-256
`f688877702105947845e3c026eec8e2d487c06d5a3739a06c22a881d02423e8a`.
Save-state format changed from Android version 82 to desktop version 92.
An early private re-save has frame 29794, slot `0x8a`, counter 3, empty queue
and load stage 0. A later re-save has frame 30693 and the same completed slot,
empty queue and stage 0; no trial fault was recorded in these bounded fields.
The local raw BIN also gave the same early counters in a separate run. These
are observations of a resumed, media-substituted session, not uninterrupted
Android execution; state restoration, media substitution and emulator version
may change device behavior. They do not establish audio correctness, successful
playback by ear, the original freeze's cause, or a repair.

[`compare_f22_freeze_resume.py`](../tools/compare_f22_freeze_resume.py) checks
all three private state hashes, the F22 core identity and the bounded counters
without exporting state or media. The early and late save hashes are
`607e8dddce5a953c5cd074581005f029faaedeb5f7137f1f2ac3f6fdde11e736` and
`01075e496a2a9566d777d9d5b1b2ea9f0bb1f925267153a49e612aa50e9d2b43`.

In a further control run with the unmodified user state and local CHD, a Right
input during the early load-wait left the Play highlight unchanged, while a
later Right input after the queue cleared moved the highlight to Stop. Another
early re-save at frame 29461 still showed slot `0x87`, counter 2, queue 3 and
stage 1. Thus this particular observed wait can appear frozen to the user even
while the frame counter advances. These are two resumed PC observations and
do not establish Android input behavior or a permanent hang.

One private counterfactual tested whether shortening the native read timeout
alone is a promising fix. [`experiment_f22_timeout.py`](../tools/experiment_f22_timeout.py)
copies the exact state locally and retimes the original read-start frame from
28276 to 29433 in *all* cases; the only difference among the three synthetic
states is the native timeout immediate (1200, 300 or 60 frames). The copies are
private experimental states, not a disc patch or release candidate. In one
PC DuckStation run per case, after 12 seconds all had slot `0x8a`, empty queue
and stage 0. The slot counter remained 2 with both 1200 and 300, but became 3
with 60. At that point their frames were respectively 30152, 30154 and 30153;
their new recorded read-start frames were 29711, 29711 and 29713. These
endpoints do not measure the exact completion times. The 300-frame variant
has no demonstrated advantage in this setup and the 60-frame variant caused
an extra retry. The retimed state, substituted media, emulator change and
single runs all limit the result. Do not apply or advertise a timeout patch on
this evidence; investigate why the native recovery/read path is entered and
test transitions without retiming.

## No.10 sample and effect controls

[`analyze_f_no10_sample8.py`](../tools/analyze_f_no10_sample8.py) verifies the
SS archive, source plan and candidate cache identities, and finds the entire
encoded sample 8 byte-for-byte in the verified F22 raw image. The first-pass
plan uses this sample for 400 events on channels 5 and 13, keys 55–79; planned
events are not an actual SPU voice trace. Comparing loop-only Welch band powers
at an assumed 44.1 kHz source clock, the converter's linear loop resampling
changes 8–16 kHz by -2.13 dB; the subsequent ADPCM decode changes that band by
+0.73 dB, for -1.40 dB source to decode. The actual sounding frequencies vary
with note pitch. These measurements do not include either chip's interpolation,
envelope, effects, voice allocation or full mix, and the ADPCM change can also
include quantization noise. They do not explain the entire reported imbalance.

[`experiment_f_no10_sample8.py`](../tools/experiment_f_no10_sample8.py)
creates a private diagnostic by retaining that sample's original linear attack
and replacing only its loop with a phase-aligned periodic Fourier resampling.
It checks PCM range, loop repeat, unchanged sample length, original media
preimage, sector EDC/ECC and the two modified raw-sector locations. A full
comparison found no changed physical sectors beyond 1892 and 1893. Its raw
image SHA-256 is
`bdfe2f221d7e855f2428db1b08e5b7e6f300f3d2dc56f4724a078e44f8d07d8b`;
it is not a release or general converter change. The new pre-ADPCM loop's
8–16 kHz difference is -0.01 dB, and the decoded loop's is +0.54 dB. The
attack/loop join changes and still requires auditory evaluation.

Using the user state, local F22 and the private one-sample image, separate PC
DuckStation runs selected No.10 and recorded about 36 seconds of audio/video
each. The original Android media URI was unavailable and each run used its
locally booted medium. In both later states the player was bound to record5
with no player fault; only the expected old or new whole sample appeared in
each 8 MiB RAM. [`compare_f_no10_sample8_audio.py`](../tools/compare_f_no10_sample8_audio.py)
verifies those private state and recording identities and uses one shared
shift to align the AAC-decoded mixes (correlation 0.9834). Across four
overlapping 5–10-second windows, the 8–16 kHz candidate-minus-base differences
were -0.049, -0.010, +0.049 and +0.174 dB. Other bands were similarly small
in these windows. AAC, mixed voices and the single-run histories confound such
small differences; the data do not establish an audible improvement or that
the sample sounded at any particular level. Do not distribute or promote the
experiment as a fix.

A separate SS control retained the same reconstructed isolated record5
driver setup but muted all 16 DSP effect returns via the prevalidated harness
plan; the monitor recorded zero mute violations over 30 seconds. The dry WAV
SHA-256 is `11fd5187d8bcd46e16f5cb6bdd52d875263d2527ff314dbc62a4b18f7d83eb76`;
the wet WAV remains the previously pinned reference. In three 10-second
source windows the dry-minus-wet difference was -3.90 to -4.82 dB at
200–1000 Hz, -4.65 to -6.86 dB at 1–3 kHz, and -0.29 to -0.56 dB at
8–16 kHz. In a shift-aligned first 10-second comparison, the baseline PS mix
was -9.26 dB against wet and -8.83 dB against dry at 8–16 kHz;
[`analyze_f_no10_effects.py`](../tools/analyze_f_no10_effects.py) records the
full bands and identities. The isolated source effect returns clearly affect
the middle bands in this setup, while this high-band mismatch persists in the
dry comparison. Capture gain, codec, mixing, emulator state and spectral
harmonics remain confounders. This is not proof of the user's missing pitch or
of the cause of the high-band difference.

## 38-candidate smoke and performance investigation

The previously unbooted private `short38-eon` image
`329ea199d40f26c1ef07df2af15d598aa9baa2a9d61ee55224772c9237148282`
was cold-booted in normal PC DuckStation `0.1-12442-gdd4a0eb77`, 8 MiB and
CPU overclock disabled, with software graphics and Null audio. Initial media
loading and core CRC/initialization made the black startup long; save states
showed progress through the original file load, wrapper checksum and resident
init before the game copyright and title screens appeared. Using states from
this same boot to continue, Sound Test No.1, No.1→22, and No.22→29 reached
the corresponding SS records 49, 19 and 23, respectively. Player bound and
fault fields were 1 and 0 in the three saved observations, and AAC recordings
were non-silent. In 10-second shift-only mixed comparisons against isolated
SS driver references, envelope/chroma scores were 0.9947/0.8634,
0.9885/0.8954 and 0.8461/0.8848, respectively. The No.29 candidate uses an
experimental bus4-to-EON policy. These are limited playback checks, not
song-identity, effect fidelity, seamless fade, all-transition or hardware
acceptance. [`inspect_f38_smoke.py`](../tools/inspect_f38_smoke.py) verifies
the exact private state, bound-core windows and recording/reference hashes.

Without recording, a No.29 converted interval advanced 798 native MAIN frames
over 1078 VSyncs, approximately 44.42 game frames per nominal 60 Hz second;
the F22 native No.29 control advanced 1198 over 1198. Two captured FPS labels
for the converted music showed 37 and 49 while video showed 60 FPS/100%.
[`compare_f29_frame_progress.py`](../tools/compare_f29_frame_progress.py)
verifies the bounded counters. These are different builds and musical phases,
one short interval each, on PC rather than Android; the counts demonstrate a
performance issue to investigate, not a proven bottleneck or full benchmark.

When starting No.29 directly from a saved 38-candidate Sound Test state with
the title music (record50) active, the custom player became unbound and faulted;
the trial fault ended at 2. Two attempts starting from the *same* saved state
and similar inputs reproduced this. A private copy with a synthetic breakpoint
at the play-error handler found its last return address immediately after
`lpr_stop`; a second breakpoint at the close-error handler captured
`lpr_stop` returning `-4`, with trial fault already 7 before it was overwritten
by close fault 9 and then start fault 2. A breakpoint at one `lpr_stop` fault
write was not reached, so do not claim where the first player fault arose or
that this is the Android Preview08 freeze. Breakpoint copies and all states
remain private; they are not patches or releases.

An exploratory rebuild with identical mapping/archive and `-O2` in place of
`-Os` has bound core SHA-256
`c898427ca1fc8cad6dcbeffb022591c52a8599a5a3559611eabbdf34fe9bc49b`
and raw image SHA-256
`2c2ed283d9f5241a8ff23cecc0eb2df4c1ee29bcb7f6b80ed53f5483bfb8c27a`.
It passed the 19-case loader instruction model with explicit BIOS/CRC/init
stubs, booted to Sound Test and played record23 with bound=1/fault=0 in one
trial. An interval advanced 996 MAIN frames over 1198 VSyncs, about 49.88
nominal FPS, but its music phase and route differ from the 44.42 observation;
no optimization benefit or equivalence is established. The experimental
compiler flag was not incorporated into the inherited catalog build ID, which
collides with the `-Os` build despite different core bytes. Identify by the
full core/image hashes; do not distribute or treat it as a release. Further
matched-phase measurements and a build identity fix are required.

## F38 lost-voice bookkeeping investigation and private candidate

An identified state from the failing title-record50 → No.29 attempt has SHA-256
`b7f131cf98c35596459ce2632fdfa55dba289ebc4e7150a1696358b52deb571f`.
[`inspect_f38_stale_state.py`](../tools/inspect_f38_stale_state.py) checks that
state, the baseline bound core hash above, five resident code windows and the
8 MiB state geometry. It reports only bounded fields. The old player's selected
bank remains pinned, inactive and unbound, with `stopped=0`; layer bound,
fault, unresolved and native fault are zero. Native voice 22 still has valid
token `(epoch=88, note=528, session=2)`, while the current epoch slot is
`(epoch=89, note=0, active=1, leased=0)`. Its old shadow lease refers to note
528, but the current voice record has a different owner/program/key. Both
ownership guards reject the old token. This is evidence of stale bookkeeping,
not proof of the particular execution path that created it or of the original
Android freeze's cause.

In the hash-identified reconstructed source, `reap()` retires an old live
layer note when no voice passes both ownership guards, but previously left its
matching `native.valid` entry set. A later `lp_stop` requires that the native
entries have cleared before completing. A candidate deletes only the local
valid flags whose note matches that retired layer note within the existing
critical section; it does not write the voice records, SPU shadow, lease or
epoch. It preserves flags belonging to a newer note. This targets one concrete
failure mechanism, not all possible causes of a stop failure.

[`build_f38_stale_overlay.py`](../tools/build_f38_stale_overlay.py) requires
the exact restored source SHA-256
`9c76358c5224fb9dc639a15614d8245911c7066205693ba6b33c639ad03b2b38`
and creates only a private overlay of SHA-256
`5d95d2374c5788ddfb38e83665c3748df7d6f413577c7f13834ec0ea3d97abaa`.
[`test_f38_stale_overlay.py`](../tools/test_f38_stale_overlay.py) compiles the
same [host fixture](../driver/test_f38_stale_reap.c) against both versions:
the baseline fails its stale-token assertion and the candidate passes it, plus
checks that owned and newer notes remain valid and that voice, SPU shadow,
dirty, lease and epoch structures are unchanged. This is a synthetic C test,
not an interrupt-race, audible or hardware test. The optional
`--stale-voice-overlay` reconstruction argument hash-checks the private source
and includes its identity in the generated catalog identity. Default builds
remain unchanged.

The experimental `short38-eon` medium built with this candidate has raw image
SHA-256 `56a19a6d4c2f8b9929f91f418f445885131b16256f26ce2baee95f3e870394c5`,
bound core `5f7e0ee0f392c367349eb5e619b559eb59e30e59f13f8751551ee037b5335fc8`,
and the same archive hash as its baseline,
`846cc5de558c8867547b1602fde6860d8bead01859641723181374d329d8177b`.
The medium is private and diagnostic only; experimental mappings, effect
policy, performance and the broader transition matrix still need validation.
The loader instruction model passed 19 normal/fault/interrupt-state cases,
with BIOS I/O, CRC and native initialization stubbed; this is not a real-game
or timing acceptance test. To reproduce the private overlay and host test
after restoring the same workspace, choose a fresh private directory under
`WORK` and run:

```sh
python tools/build_f38_stale_overlay.py --workspace "$WORK" \
  --out "$WORK/srwf-recovery/private/my-stale-test/srwf_layer_native.c"
python tools/test_f38_stale_overlay.py --workspace "$WORK" \
  --overlay "$WORK/srwf-recovery/private/my-stale-test/srwf_layer_native.c" \
  --out "$WORK/srwf-recovery/private/my-stale-test/test-report.json"
```

The F38 media are assembled with the existing `short38-eon` reconstruction
and media commands described earlier in this record, adding
`--stale-voice-overlay` pointing at this exact overlay when reconstructing.

In ordinary PC DuckStation with 8 MiB RAM and CPU overclock disabled, the
candidate was cold-booted to Sound Test. One saved state had title record50
bound without fault. From that same state, two attempts with slightly different
input timing selected No.29; each later reached record23, bound, with player
fault and trial fault both zero. In one of them, later snapshots show the
source-step counter advancing from 36,290 to 46,279. The audio backend was
Null, and these observations do not demonstrate audio fidelity, fade quality,
the original user's failure, or a full transition matrix. The title state and
musical phase differ from the baseline failure, so the observations do not
isolate the candidate as the reason for the successful transitions.
In a separate continuous trial, Sound Test No.8 → 15 → 16 reached records
6 → 8 → 7 with bound=1 and both fault fields zero at the saved observations.
The No.16 snapshot happened while `busy=1`; after loading that state and
running further, `busy=0` and source steps advanced from 53,112 to 59,150.
The test used one sequence of timings, not a restart between No.15 and No.16,
and does not reproduce the original Android report's media or history.
The same No.8 → 15 → 16 sequence was also run once with the baseline F38
core, from its separately saved title state: records 6 → 8 → 7 were bound,
with player and trial fault zero. Thus that successful route does not establish
that the overlay fixed a failure; the title-to-No.29 attempts also started from
different saved musical phases. Both cores used unmodified desktop DuckStation.
[`inspect_f38_stale_candidate.py`](../tools/inspect_f38_stale_candidate.py)
verifies all eleven private state hashes, both cores and five resident code
windows per state. In the observed No.29 interval the main counter advanced 995 times
over 1196 VSyncs, about 49.92 nominal FPS; the unmatched previous baseline
interval cannot establish whether performance improved or regressed.

The same overlay has also been built into a separate `evidence22` diagnostic
core and private medium, closer in mapping scope to the distributed trial.
The unbound core SHA-256 is
`77fa1c1dd06e59593159c6e668651942f5dd63647db34dbf1d987b7927f94e54`,
bound core `ef5c1ed18ed2849829a604444cf271e27f35ca9d4414229162c8117491f5cab2`,
and raw image `ea4dd0504eff30f32b93861908b456c2795a057cf85dff73c79d207563583126`.
Its mapped archive matches the previous F22 diagnostic archive SHA-256
`a358c5679708fdb852fe928d2c2f70c13bf77c675ffe9bf6a82bafa3b3d4a9cd`.
It is a new build, not the distributed F22 image or Preview08, and is not a
deliverable. Its loader instruction model also passed 19 cases with BIOS I/O,
CRC and native initialization stubbed. Do not carry over the F38 observations
to this medium.

The F22 candidate was independently cold-booted in the same PC DuckStation
configuration and taken to Sound Test. In one continuous title → No.8 → 15 →
16 attempt, the saved observations show records 50 → 6 → 8 → 7, bound and
with player and trial faults zero. After resuming the No.16 state, source steps
advanced from 43,590 to 49,604 and the same record remained bound without
fault. A second No.8 → 15 → 16 attempt recorded approximately 61 seconds of
H.264/AAC video and audio; its three saved states also show records 6 → 8 → 7,
bound with faults zero. After decoding AAC to stereo 44.1 kHz PCM, the 5–10,
25–30 and 45–50 second windows have RMS 0.043473, 0.091595 and 0.048965.
These values establish non-silent capture only, not a diagnosis of intermittent
fade noise. The private MP4 SHA-256 is
`6765f2e23ef404bade75b1f9c227fb34cfc7bca6eadf1e3c6dccc8b79c95514c`;
the decoded private WAV SHA-256 is
`143bb7cf475476d70f77acc1033a1df607fadd2e3d7a62559e9176b02415436c`.
The WAV was decoded with `ffmpeg -v error -i INPUT.mp4 -map 0:a:0 -ar 44100
-ac 2 -c:a pcm_s16le OUTPUT.wav` into the private workspace.
[`inspect_f22_stale_candidate.py`](../tools/inspect_f22_stale_candidate.py)
verifies eight private states, the candidate bound core and code windows,
and the capture, decoded-audio identities and non-silent windows. The test did
not use the reported Android state, did not restart
between No.15 and No.16, and cannot establish sound quality, sporadic fade
noise, general transition safety, or the cause of the distributed build's
reported freezes. A first navigation attempt had already entered the game's
automatic demo; it was discarded and the route repeated from an earlier boot
state. The successful route does not compare an identical baseline history.
The resumed No.16 interval also advanced 588 MAIN frames over 720 VSyncs,
49.0 frames per nominal 60 Hz second. This is one PC interval, not a matched
baseline performance comparison; the game-speed issue remains open.

An exploratory follow-up requested 40 saves while that No.16 candidate state
was running and confirmed the recorded source-step counter advanced from
45,118 to 56,018. The serialized PC field fell in native game code for 38
samples (33 at three addresses near or just after `_SsVmFlush`) and in the
resident tempo/reap functions once each. The script
[`inspect_f22_pc_samples.py`](../tools/inspect_f22_pc_samples.py) checks the
40 private-state hashes, core windows, ELF identity and player state before
reporting those bounded counts. Save-state capture can synchronize with
guest or emulator scheduling; these are not random samples, execution-time
percentages, or a basis for assigning the slowdown to `_SsVmFlush`. Direct
timing or a calibrated profiler is still needed before optimizing.

A follow-up debugger pause/resume sample concentrated near the same native
sound code both with converted No.16 (98 of 120 samples) and with native No.29
(120 of 120). The native MAIN counter continued advancing; the converted score
also advanced. Each sample pauses execution, host-time intervals do not establish
random guest-cycle timing, and the songs/builds differ. This control reinforces
that these PC counts cannot diagnose the slowdown. The identities and counts
can be checked with [`compare_f22_gdb_samples.py`](../tools/compare_f22_gdb_samples.py);
the local socket-pair bridge only provided debugger connectivity, with no
modification of the DuckStation binary. Stop using this sampling method as a
performance profiler without further calibration.

## Three additional full-F mapping candidates

The existing phrase and inventory reports contain three further candidates
with the same single best SS registration in both strict and octave-tolerant
analyses, and with canonically admitted banks:

| Sound Test | PS archive | SS record candidate | Existing short-phrase evidence |
|---|---:|---:|---|
| No.20 | 16 | 16 | 77 coherent notes, longest run 24, one PS channel |
| No.27 | 21 | 21 | 51 coherent notes, longest run 16, three PS channels |
| No.39 | 34 | 38 | 91 coherent notes, longest run 30, one PS channel |

Their earlier long-phrase classification remains **limited or conflicting**;
the short matches cover only 3.8%, 2.6% and 6.8% of PS notes respectively.
Reverse-pitch controls had no qualifying matches for these rows, but that is
not a calibrated false-positive probability. Existing inventory features
designate the No.27 and No.39 rows as multi-feature candidates and No.20 as
weak or conflicting. These are candidates, not confirmed identities.

`short41-eon` adds those three mappings to the prior 38-candidate profile,
requires the hash-identified phrase reports and verifies the reported limits,
best candidates, reverse controls and distinct competitors. It retains the
same experimental effect policy, SS33/60 ambiguity and the five remaining VAB
refusals. The private build was made with the stale-voice overlay; its unbound
core SHA-256 is
`36c984338e7c7e81b38fd665c23f45e9274bb6cf540e372fa0e4e91ca7b150de`.
The private raw medium was fully sector-readback verified and has SHA-256
`53e777f1a3a9ed591f9e3be0a9441ea6c1dcb9122f6aa32a23c9a007a703ca4a`;
the bound core is
`94cc9c2e406d7ade124ca2f2b6a54820362c4d9e4d4b3d5fd46c657df9472f0a`.
The linked SoundSelect label hook passed 14 synthetic MIPS cases. The private
image was then cold-booted in PC DuckStation with 8 MiB and CPU overclock
disabled. In one continuous Sound Test sequence No.20 「空飛ぶマジンガーZ」,
No.27 「復活のイデオン」 and No.39 「力と技」 each reached SS records 16,
21 and 38 respectively, with bound=1 and both player and trial faults zero.
Each was recorded for approximately 19 seconds. A shift-only comparison of
the first eight seconds of each isolated SS reference against its corresponding
capture gave envelope/chroma scores 0.9983/0.9175, 0.8021/0.8828 and
0.9943/0.8707. Each selected reference scored higher than the other two in
this limited three-way comparison. [`inspect_f41_new_songs.py`](../tools/inspect_f41_new_songs.py)
verifies the private states, core, captures, reference identities and the
comparison. These results confirm playback of the selected SS recordings;
they do not establish that those registrations are the correct counterparts
of the original PS songs, nor do AAC captures establish audio fidelity or
absence of missing notes. No full transition, Android or all-F acceptance is
implied; this private image is not a distributed trial.

## No.49 candidate and further original-audio comparison

The same private 41-candidate medium leaves Sound Test No.5, 6, 7, 30, 35,
45 and 49 on the original PS playback path. A PC DuckStation run selected and
recorded those seven original tracks; saved observations show the custom player
unbound and trial fault zero. The UI displayed No.49 「増援部隊出現」. Its PS
archive42 has a limited long-phrase best candidate SS46 in both strict and
octave-tolerant reports; the eight-note analysis found 49 coherent notes over
two PS channels, longest run 25, with 24 notes for the next distinct candidate
SS62. The saved reverse-pitch control has no SS46 result.

For the original PS No.49 capture, the first eight seconds of ten isolated SS
references were searched with one shift, no time warp. SS46 ranked first:
envelope/chroma 0.9894/0.7476, combined objective 0.8685; SS62 scored 0.7306.
Among those ten, SS1 was next at 0.7862. This is supporting evidence for
PS42→SS46, not a complete 65-way identification or subjective audio verdict.
PS loading/fades, AAC, timing and arrangement affect the comparison.

The same comparison gave first-place SS0, 0, 27, 3, 27 and 43 for No.5, 6,
7, 30, 35 and 45 respectively. Several disagree with the weak sequence-based
best candidate or have close competitors, so no new mapping is adopted for
those six on this evidence. [`compare_f_remaining_audio.py`](../tools/compare_f_remaining_audio.py)
checks all seven private states, media/capture/reference hashes and repeats
the limited comparison without exporting game data or audio.

`short42-eon` adds only PS42→SS46 to `short41-eon`, guarded by both phrase
reports and the verified diagnostic effect-pair report. SS46 is one of the
original canonical refusals: this uses an experimental binary bus4-to-EON
policy, not independent Saturn DSP emulation or canonical admission. Four
other refused SS records remain outside this diagnostic. The private unbound
core SHA-256 is
`6bf1c4176fb92e3836c316dc6425ed635f6a34cf4037325b0cb0ea512c050cab`,
and the sector-readback-verified raw image SHA-256 is
`33ba794e628e300f2d8cd3bd2913c40a0dd6a13f1edf53d57d17167a776e455a`.
The corresponding bound core SHA-256 is
`3eb123e9f7b8c35c8225e4b32a790a770656494a46f1340a1325b2b7a65fdbad`.
This is a separate diagnostic, not a completed release of F.

The 42-candidate image was subsequently cold-booted in PC DuckStation with
8 MiB and CPU overclock disabled. In one Sound Test run, No.49 reached record46,
bound, with player/trial faults zero. An approximately 30-second AAC capture
was compared with the isolated SS46 reference: shift-only eight-second
envelope/chroma scores were 0.9928/0.8856. The comparison supports that the
selected SS material played; this does not accept full sound or effect fidelity.
[`inspect_f42_no49.py`](../tools/inspect_f42_no49.py) verifies the identities,
state, core windows and comparison. The first navigation attempt accidentally
entered a new game; it was discarded, and this observation comes from the
subsequent confirmed Sound Test run.

An explicitly experimental audition package
`SRWF_F_SS_CANDIDATE42_TRIAL01` was delivered to Drive. Its exact file IDs,
hashes, Android split-ZIP instructions and limitations are recorded in
[`candidate42-trial01-drive.json`](../manifests/candidate42-trial01-drive.json).
The CHD passed `chdman verify`, the original diagnostic image passed sector
readback, and libarchive reproduced the CHD hash from all four ZIP volumes.
Drive metadata confirmed each part's name, size and parent; it did not return
remote byte hashes. Android extraction was not directly tested. No claim is
made that this resolves the user's earlier freezes or intermittent fade noise.
