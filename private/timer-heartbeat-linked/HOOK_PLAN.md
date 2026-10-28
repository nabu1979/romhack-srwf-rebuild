# F heartbeat hook/preimage and allocation plan

2026-10-28 UTC. Read-only original/v007 analysis. No patch, media build, GUI action or IRQ activation by this analysis. Original EXE SHA2568b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d verified. Accepted v007 resident45056 bytes SHA2560c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1 verified.

## Recommended arm hook: one JAL replacement

Use80053FE4 rather than replacing two words at80053FEC. The original80053FE4 is JAL800FA8B8 and80053FE8 is NOP, returning at80053FEC. Replace only the JAL target with a native-first wrapper; leave its NOP delay intact. No accepted v007 patch overlaps this site.

The native800FA8B8 wrapper has24-byte frame, saves ra, calls800FA668 with delay-slot a0=0, restores ra/SP and returns. It has no caller-stack input arguments. A new ABI wrapper may save its caller ra, invoke this native routine, preserve **all returned GPR/HI/LO outputs** while running arm, then restore outputs and caller control return80053FEC. Preserve native callee-saved values and restore the additional frame. Do not reexecute the displaced call twice. Its temporarily changed call stack is intentional instrumentation, not byte-identical native execution.

Why not80053FEC: that site's first word is a0=127, second is JAL800FA618, with a1=a0 in the third word delay slot80053FF4. Generic two-word replay would mishandle the call and its delay/RA. The one-JAL wrapper above avoids that relocation entirely.

## Terminal hook classification

For all entry hooks below, custom register-save/guard/restore occurs before replaying the displaced native pair, with native incoming SP restored first. Every rejection/no-op path must still execute the pair exactly once and resume atsite+8. Save HI/LO when the custom guard calls native helpers. The internal-call flag distinguishes own registrar/config work from native takeover.

| Site | Native first pair meaning | Guard / continuation |
|---|---|---|
|800FA7E8|BEQ v0,zero,800FA80C; NOP|Only v0==0 terminates. Preserve condition across guard; taken resumes800FA80C, otherwise800FA7F0. Do not blindly copy original PC-relative displacement into extension.|
|800F7698|SP-=24; save s0 at SP+16|Unconditional sound-stop terminal hook; resume800F76A0.|
|8006A234|SP-=24; save ra at SP+16|Unconditional reset terminal hook; resume8006A23C.|
|800674B8|SP-=24; lui v0,8014|Unconditional teardown terminal hook; resume800674C0.|
|80102F68|SP-=40; save s1 at SP+20|Terminal if a0==6 and not own registrar call; resume80102F70.|
|8010F73C|t0=a0&FFFF; signed v0=(t0<3)|Terminal if low16(a0)==2 and not own config call; replay before native branch at8010F744.|
|8010F874|v1=a0&FFFF; signed v0=(v1<3)|Terminal if low16(a0)==2 and not own reset call; replay before native branch at8010F87C.|

Eight-byte preimage SHA256 (validate original identity first):

-80053FE4:9faca65109f87654e07ccdb13ffd780c8fdc33227e6a4cf60edaad05c1d52304 (recommended one-JAL hook with unchanged delay)

-80053FEC:00ce5821c272dda68cdcd3f377fbd926861979cdf3f44b6ea1640538ea7d64fe (rejected generic hook)
-800FA7E8:d0d63692b45328a79f19928e1e7087d37a1070956ee8d668ce5aae4ac0ab86cc
-800F7698:bfaa7a28ac98267587df4854b98c2ed0053aa47586ce317f33dc3906454748ef
-8006A234:e8fae7347ae8681990d0f5661e4142b4d2cb15c451cfdeec3d1a392d2a292c8f
-800674B8:3d7d458aad0e16260fdc4cd532d400abe84870c467f4d238f31e02badd836f0a
-80102F68:1c8998cdc709bbbde5a99a659cc0d84a0dc19882fe2986ecca5042beedf93d0a
-8010F73C:7480bbcee21dd0784442de56ec699fd86ca12c7b307d038b41cbcdc3bfad24ed
-8010F874:61a85ccefc5b2844aac0b65abcc90e8b6e9fed2dd842a21fd6007a0fb60c144d

Conservative linear main-image direct J/JAL/branch census found no targets into the second word of these hook pairs or into80053FF4. This is bounded evidence, not proof against indirect/overlay entry. No listed hook overlaps current v007 patches.

## Actual resident append basis

Accepted image occupies[80200000,8020B000). ELF text[80200000,80204670); existing BSS zero range[80209F30,8020A8C0). Accepted critical helper symbol=80204640. Existing diagnostic builder appends at8020B000, adds code/zero ranges to validated loader contract, and recomputes image identity/chunk checks; reuse that method, not raw writes into a running emulator.

A new separate candidate can reserve an8192-byte append[8020B000,8020D000): code below8020C800, diagnostic state[8020C800,8020D000). This is a proposed linked allocation, not an emitted build. Assert actual code end<=8020C800, zero all state explicitly via loader zero_range, preserve accepted45056-byte prefix byte-for-byte, and regenerate full contract reserved_end8020D000. Do not combine with prior trace extension at8020B000: derive from clean v007, not runtime-trace-new.

The accepted full image totals53248 bytes under this allocation, two existing loader chunks(32768+20480), below its four-chunk limit. Verify loader/ownership bounds in the actual generated contract; abort if any code/data/SP/BSS or hook overlap. Loader init entry and all existing patches remain unchanged except explicitly added heartbeat hook entries. Do not copy diagnostic builder's unrelated patch-filter decisions without review.

## Required linked checks

1. Original/v007 SHA and every actual hook-word preimage authenticated before output; no partial hook install on failure.
2. Native-first arm executes native once, preserves its returned values and resumes80053FEC; arm failure does not change hardware/native outputs.
3. Each terminal hook replays displaced native effects once; alternate branch covers both v0 cases; low16 counter selectors preserve full original a0.
4. Own registration/config bypass does not recurse; foreign index/counter bypass remains byte-equivalent after guard.
5. Whole GPR/HI/LO/SP preservation around custom code, bounded instruction/stack usage, load-delay hazards absent, code/state separation asserted.
6. Loader failure keeps original path; existing accepted music/allocator/tail patches not silently removed or displaced.

Loader detail: `make_contract` owns SetMem at800671B0 automatically; remove that one existing entry before passing inherited patches, then let it re-add it. This is required API behavior, not dropping SetMem. With original21 patches including SetMem plus new1 arm and14 terminal words, total36 stays within the40-hook guard. Generated wrapper4096-byte fit must still be tested, not assumed.
