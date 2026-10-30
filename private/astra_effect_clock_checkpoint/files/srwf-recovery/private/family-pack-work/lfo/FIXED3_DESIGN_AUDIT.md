# Fixed-three-phrase diagnostic: concrete design audit

2026-10-30 02:36 UTC. Read-only original-source/header analysis and six original
allocator instruction-model cases. No assets, driver changes, GUI or production
adoption. Detailed release/routing evidence: [PHRASE_RELEASE_ROUTING_AUDIT](PHRASE_RELEASE_ROUTING_AUDIT.md).

## Decision

**Reject the 44.1-kHz construction with the conservative source-model tails on
capacity. A 22.05-kHz, chosen-phase three-phrase diagnostic is a practical
conditional next candidate, not a demonstrated whole-F bank fit or quality
acceptance. Prefer that one diagnostic over implementing PMON pair hooks first.**
Keep the old sample initially. Before asset generation/activation,
establish the intended route's actual native bank/free-list extents and preserve
existing SE/reverb; do not remove SE banks or alter allocation policy to make it fit.
Do not shorten the waveform to the fitted PS release time merely to pass capacity.

## Native capacity: real constraints, not the 400000-byte analysis cap

Verified original EXE SHA256
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`
and complete original BIN SHA256
`4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25`.
Original ISO `SE.BIN;1` is at LBA 71483, length 6,057,464, SHA256
`018a62ed7202c34cdf9b0f619ed7fc02de31bfa7d8f99d638e735fe2b1c1da86`.
All 160 self-relative SE entries were checked against VAB header/length/sample
tables in memory; no archive or samples were saved.

- Original `SpuInitMalloc` at `800FE9A8..800FE9F8` creates the free tail at
  **0x1010**, with size `0x80000-0x1010`, using 8-byte allocator alignment.
- Original startup sets reverb type 4 at `80053FB0`; its pinned table value at
  `8012D4CC+16` is `0xF204` in 8-byte units: workspace **0x79020..0x80000**,
  28,640 bytes. This shared native workspace is not available to music.
- SE record 0's sample body is **91,104 bytes** (VH 22,560 bytes, 29 samples).
  Under the fresh/common-only first-fit layout it occupies `0x1010..0x173F0`.
  Therefore the nonoverlapping music ceiling is **400,432 bytes**:
  `0x79020-0x173F0`, not a generic 512-KiB or diagnostic-400000 assumption.
- The original SE loader also calls `SsVabOpenHead(VH,-1)` at **8005535C**;
  BGM does so at **80054690**. Both use `SpuMalloc`. Four SE cache/context slots
  and their close paths exist (`80055240..80055394`, `80055EFC..80055FEC`).
  Additional banks consume the same heap, rather than a separate protected pool.
  SE record 148 is 115,216 sample bytes; records 155..159 are 96,656 each.
  This does not prove which combinations occur in a specific scene.
- `SpuMalloc` checks a reverb-reserve flag at `8012D054`; initialization at
  `800F6E70` clears it. No positive runtime reserve state was observed here.
  **Successful allocation is not itself proof of reverb nonoverlap.** Preserve
  the actual workspace and check the allocated interval independently. Do not
  set that flag or rewrite the allocator as a workaround in this audit.

Useful source-supported *ceilings*, before fragmentation, are:

| Coexisting unchanged SE bodies | Music bytes below native type-4 workspace |
|---|---:|
| common record 0 only | 400,432 |
| common + largest optional bank | 285,216 |
| common + largest + one 96,656-byte bank | 188,560 |

These are conditional layouts, **not captured current free space**. In particular,
two optional banks are not a claim that those exact records coexist on No17.
There is no single all-scenes reserved music budget established by the present
source. A concrete intended SE/voice route or later assigned SPU-state inspection
must resolve that remaining question; do not demand an impossible global proof
or assert whole-F failure from a hypothetical combination.

### Actual cache replacement and failure behavior

The loader does **free-before-allocation**, not automatic arbitrary-slot eviction:
`8005507C..80055094` copies the command's selected slot into control+0x15A and
calls `80055EFC`. That function closes playing sequence users associated with
the outgoing cached bank, clears the cache ID/count, and calls SsVabClose at
`80055FC4` (which reaches SpuFree). The preceding `8005506C -> 80055E64` stops
the four active SE sequence contexts but does not free all four cached banks.
The other cached bank bodies remain allocated. The second SE-load request path
at `800557D4..80055810` uses the same selected-bank close before file loading.

At `80055390`, an OpenHead return of -1 branches to `800556F8..80055730`: clear
load state, advance/decrement the queued command, return 0. The inspected path
does not evict another bank, retry a smaller bank or restore the old bank. A new
cache ID is published only after transfer completion (`8005576C..8005577C`).
Later playback scans the four loaded IDs (`80055C04..80055D7C`) and returns 0
when absent (`80055D80`); that path does not transparently load a fallback.
**Known risk:** expanded music can make a real subsequent SE load fail after its
outgoing cache has already been freed, leaving the requested effect unavailable.
Allocator success that overlaps reverb is a separate risk if reservation is off.

This is less pessimistic than requiring all cache bodies to grow simultaneously:
the outgoing selected bank is freed first. It still needs an intended-route test,
because other cache slots remain. The original F music inventory gives useful
context: maximum native music VB is **258,864 bytes** (archive 55), and original
No17/archive17 is **246,688 bytes**. The proposed half-rate full-tail bank is only
**7,712 bytes above the stock maximum** and 19,888 above original No17. This is
a credible diagnostic-size increment, not evidence that every native route has
that spare space. See the hash-bound [original archive inventory](../../reconstruction-v5/mapping-inventory/generated/ps-archive.json).

Six bounded runs executed original SpuInitMalloc/SpuMalloc/coalescing instructions
with an authored fresh heap, common-bank allocation and type-4 exclusion enabled
in the fixture; all had zero modeled load hazards. The 437,984 and 434,272-byte
requests failed. A 363,920-byte request prevented a subsequent 115,216-byte SE
allocation. A 266,576-byte request admitted that SE bank, then rejected a further
96,656-byte bank; the existing 95,088-byte music bank admitted both. This verifies
the conditional arithmetic/allocator behavior, not the real guest free list or
its reserve flag. No CD/SPU hardware transfer was modeled as successful sound.

Original capacity anchors are independently bound by function hashes:

| Original region | SHA256 |
|---|---|
| `800FE9A8..800FE9FC` SpuInitMalloc | `06516a85f8bc83f5d39d6e53e6fc8ebd70e2db60d7ecae13f7f59b1e10006297` |
| `80101BD8..80101EA8` SpuMalloc | `5d4a3d51abdd85614c55275655d70afd8f0462edfdbed99ddc4920b72050b247` |
| `80055344..80055398` SE OpenHead | `94a8525830345ac2b35b3445ea00a6ba6ce34abde70941484b3385d8fa599b4f` |

Historical contracts and limitations: [native sound contract](../../../repo/docs/PS1_SOUND_CONTRACT.md),
[reverb contract](../../../repo/docs/PS1_EFFECT_FEASIBILITY.md),
[native loading model source](../../../repo/tools/verify_psf_native_load.py).
Their historical snapshot inputs were not read or treated as current runtime state.

## Release extent and half-rate tradeoff

Nominal gates are 195,560 / 100,000 / 107,986 output frames. The source scalar
model's scale-0 conservative release bound is **65,474 output frames** per note;
the fitted native PS rate-12 exponential release takes **22,264 envelope ticks**
from maximum envelope after release entry. Neither includes unknown KOFF skew,
pause/tempo changes, terminal interpolation or reverb decay. The latter is not
an equivalent source-release bound. Post-gate bends (3 / 6 / 0) must be baked too.

The following independently recomputes each block rounding and one terminal block;
old bank retained, no scheduling margin added:

| Waveform extent | 44.1-kHz phrases / total bank | 22.05-kHz phrases / total bank |
|---|---:|---:|
| gates only | 230,672 / 325,760 | 115,376 / 210,464 |
| gates + fitted native release ticks | 268,832 / 363,920 | 134,448 / 229,536 |
| gates + source scale-0 release bound | **342,896 / 437,984** | **171,488 / 266,576** |

44.1-kHz conservative tails exceed even the common-only ceiling by **37,552**
bytes; deleting the 3,712-byte original sample still leaves **33,840** too many.
22.05-kHz conservative tails leave **133,856** common-only bytes, or **18,640**
after one largest optional SE bank. They do not fit the two-optional-bank ceiling.
Unknown fragmentation can reduce usable contiguous capacity further.

**Half-rate playback must use constant SPU pitch 2048, not 4096**, to preserve
nominal duration and the baked 172.265625-Hz modulation. This trades bandwidth
(properly antialias below 11.025 kHz) and actual Gaussian/interpolation behavior;
it is not a free compression or established transparent quality change. Test the
real decoded waveform. For scale only, an extra 1,470 output-frame margin per
phrase would make the half-rate bank 267,840 bytes, leaving 17,376 under the
one-largest-SE ceiling; 1,470 is **not** adopted as a proven timing bound.

The old 59-MB number stores all 256 starting phases explicitly. It is irrelevant
as a rejection of these three chosen-phase trajectories; it remains relevant
only if that particular exhaustive representation is demanded.

## Minimal immutable route: one voice, no double modulation

Current actual VAB has **17 native programs / 20 tones / 17 samples**. The
profile's 15 *source* programs are a different count. Append derived regions,
samples and native programs **17/18/19** (not native 15/16, already used), each
new native program one key-78 tone. Retain source program 11, channel 12, original
key/velocity/gain/pan/ADSR. Conservative totals: 20 native programs, 23 tones,
20 samples; +1,536 VH bytes in CPU RAM, not extra SPU sample RAM. The resulting
12,832-byte VH remains below the existing adjacent 48-KiB BGM header-buffer
boundary with its dummy SEQ/header; authenticate the actual packed geometry.

Transform only the six authenticated immutable first/steady note records into
the derived region/sample IDs, with every other event and ordering preserved.
Do not match a mutable global ordinal at runtime. Corresponding native maps,
profile/keyfits, metadata, descriptors and VAB associations must validate together.
The exact event identities and corrected map are in the linked release audit.

A narrowly tagged phrase calculated-values path must output the selected constant
pitch (4096 or 2048) and zero baked amplitude correction through existing
`slp2_values`, **without bypassing its CC7/11, pan/master/native-ADSR refresh**.
Do not bake envelope/gain twice. Preserve normal lease/epoch, single returned
voice, native gate/KOFF/tail/steal/Stop/Close rules; no extra voice or streaming.
Maintain oscillator bookkeeping for other/future notes, but do not apply source
bend/PLFO again to the phrase. Do not loosen the existing fixed-trajectory guard.

The phrase explicitly selects a starting oscillator phase and nominal time
trajectory. That differs from current per-slot free-running phase and may drift
from late score/KOFF dispatch. Unanticipated external bend/time controls require
an explicit fail-closed or diagnostic quality policy. Natural sample end is not
a substitute for source release or a safe VAB-close witness. Pause, forced stop,
SE steals and reverb lifetime must be tested before any production claim.

## Smallest next gate

**Comparison recommendation:** half-rate phrases keep ordinary single-voice
allocation, avoid sample-edge CPU work, and isolate new behavior to three immutable
events. Their cost is a concrete ~267-KB bank plus bandwidth/phase/timing
approximation. PMON has an attractive ~1-KB ideal loop arithmetic cost and
sample-rate delivery, but would first require new adjacent-pair admission,
synchronous either-member PMON revocation, foreign-mask/Flush safety and helper
tail lifetime changes in the shared allocator. Existing gate overlap is 17
(release excluded); no spare adjacent voice is established. Its actual decoded
waveform and ~2.41-cent ideal fixed-factor errors remain unaccepted too. Thus
PMON is the next comparator if the bounded phrase evaluation fails or is
unacceptable, not the first shared-driver implementation here.

After root approval, inspect the actual native allocations for one declared
No17/record14 + unchanged SE/voice route when the GUI is assigned; confirm a
contiguous interval for the **full half-rate bank plus declared timing margin**
below the existing reverb start, and preserve all existing banks. Then, and only
then, generate one isolated half-rate chosen-phase diagnostic with immutable
routing tests, full release/forced-lifetime tests and decoded/Gaussian oracle
comparison. Perform a bounded source-versus-diagnostic listening comparison;
report bandwidth, phase and nominal-time differences explicitly. Do not start a
fifth clock scout, build a PMON driver, or mark record14/full-F complete by default.
