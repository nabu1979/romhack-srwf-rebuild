# No17 fixed-three-phrase allocation observation protocol

2026-10-30. Authored static protocol, not an actual guest observation. No emulator,
media, hooks or original-code outputs were created by this audit.

## Identity and validated native indexing

Original `SLPS_017.27` SHA256
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`
was rechecked before reading the following original functions. Addresses are PS1
virtual addresses; all multi-byte values are little-endian.

Let C = `0x80145820`.

| Scalar | Address / interpretation | Original supporting site |
|---|---|---|
| Current music VAB ID | signed16 C+0x14E = 0x8014596E | 80054690 OpenHead / 80054698 store |
| Cached SE record, i=0..3 | u16 C+0x564+2*i = 80145D84+2*i; FFFF absent | 8005576C..7C publish after transfer; 80055F30/FC8 close |
| Cached SE VAB ID, i=0..3 | signed16 C+0x57C+2*i = 80145D9C+2*i | 80055364..388 store/load; 80055FBC close |
| SE cache use/count byte | u8 C+0x560+i | 80055FB8 clears; not an allocation-size field |
| VAB state, j=0..15 | u8 801512A8+j; 0 unused, 2 open/pending transfer, 1 completed native transfer path | 80101F84..2008 / 801022B8..C4 / 80102444..58 |
| VAB body start A[j] | u32 80151308+4*j, byte address in SPU RAM | 80102214..1C allocation return; 80102384..390 transfer target |
| VAB body size B[j] | u32 801512C0+4*j, bytes | 801022A0..B4 cumulative sample sizes; 80102360..68 |
| Allocator table pointer P | u32 8012D0C4 | 800FE9D4 / 80101C58 |
| Allocator configured capacity N | u32 8012D0BC | 800FE9E4 / 80101C8C |
| Last occupied table index T | u32 8012D0C0 | 800FE9DC / 80101DA4 / 80101E34 |
| Reverb reserve flag / start units | u32 8012D054 / u32 8012D058 | 80101BDC..C28 |

Each allocator row is `{tagged_start:u32, size:u32}` at P+8*k. Start mask
`0x0FFFFFFF`; bit31 denotes free block, bit30 denotes final free tail. An ordinary
allocated row has neither bit. `0x2FFFFFFF` is an internal unused/sentinel value
seen by coalescing; do not count it as an allocation or usable free interval.
Decode only a paused consistent table, bounded by validated N and T, not an
unbounded pointer walk. If T is outside N, pointers outside ordinary RAM, flags
unknown, intervals overflow, or rows ambiguous, report incomplete; do not force
an interpretation. Fresh init tail is 0x1010..0x80000, not a fixed actual layout.

## Minimal GUI handoff (existing inspector only, no new execution channel)

Use the GUI owner's allowed on-screen scalar inspector/memory-view controls.
Do not export RAM, load a saved state, use process memory APIs, execute debugger
scripts, or install a new observer. Manually transcribe only the bounded scalar
fields below. If that UI cannot expose them, stop at that observation gap; this
protocol is not authorization to create instrumentation.

1. Bind candidate media hash and own runtime record=14 / VAB association to visible
   sound-test No17. Wait until loading is complete. Pause through existing GUI.
   Capture music ID m, state[m], A[m], B[m], actual reverb workspace start, native
   reserve scalars, four SE pairs, and all 16 VAB state bytes. State0 stale table
   values must not be interpreted as live. Require state[m]=1 and B[m]=242464
   (`0x3B320`), not the old 266576/245152 proposal. Validate m in0..15 before indexing.
2. For every live VAB j (not merely the four cache slots), transcribe A[j], B[j].
   Associate every non-FFFF SE cache entry with a valid completed VAB ID. Pending
   state2, absent/mismatched associations or unidentified live banks make the
   snapshot incomplete rather than safe by default.
3. Independently validate the allocator row matching each live A[j], with its
   allocated size >= B[j]. A successful OpenHead alone is insufficient. Capture
   P,N,T and bounded row intervals/flags only if needed to establish completeness,
   fragmentation, and largest contiguous free interval below reverb. Preserve
   small scalar intervals, not a memory dump. Do not assume a fixed pointer or
   infer free space solely from sum-of-sizes.
4. Read actual reverb start through the existing SPU register view if exposed
   (workspace register at 0x1F801DA2, units8). Expected type4=F204 →79020. A static
   default table does not prove the current register. If unavailable, explicitly
   label 79020 as the source-bound default and the actual-workspace check pending.
5. Resume and select/replay once using the normal UI; cause only the declared
   existing menu SE, then repeat the paused scalar snapshot. Observe own musical
   progress/fault0 and retain any SE load failure. This proves only that finite
   sound-test/menu route, NOT battle voice/SE coexistence or all scenes.
6. For a controlled budget comparison use unchanged original No17 with the same
   cold-start/UI route. Original archive17 sample body=246688 (`0x3C3A0`). Capture
   its actual B[m], live SE IDs/sizes and below-reverb free intervals as above.
   Do not compare source record14 against original PS archive14 (243824 bytes).
   If histories/cache identities differ, report the mismatch; no universal
   first-fit/fragmentation equivalence follows from the smaller candidate size.

## Required inequalities and claim boundaries

For M=[A[m], A[m]+242464), require byte arithmetic with no overflow,
A[m]>=0x1010, A[m]%8=0, end<=0x79020 (or earlier actual reverb start). Thus no overlap
with R=[0x79020,0x80000). For each other live allocation S=[A[j],A[j]+B[j]), require
`M.end<=S.start OR S.end<=M.start`; also compare against the complete allocator's
other allocated rows, excluding M itself. Reverb flag0 does not waive this test.
No observed overlapping row may be relabeled free to pass.

Candidate budget inequality is statically exact: 242464 <=246688, saving4224 bytes.
This is music sample-body demand, not a claim that cache allocation has succeeded.
SE records/bodies/cache policy are unchanged; require same observed live SE set
and no increase in its allocated sizes for this comparison. A smaller request
can change a first-fit placement after fragmentation, so the budget inequality
alone is not actual nonoverlap or preservation of every future SE load. The native
selected-slot free-before-allocate path still risks a missing requested bank after
a failed load. Maximum-contiguous-free (not total-free) controls the next request;
its outgoing selected bank may first be freed/coalesced. Do not simulate that by
mutating the guest or claim an unobserved request succeeded.

Stop after the declared finite observations and normal no-state close. Report:
actual music interval; actual/unknown reverb start; all live bank intervals and
cache associations; matching allocator bounds; stock/candidate demand; observed
menu SE result; remaining battle/cache-history/release-lifetime gaps. Neither a
static capacity result nor this finite protocol certifies full-F quality.
