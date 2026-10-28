# BGM ownership / scheduling core

These are original portable C staging components, **not a playable game driver**.
The SPU adapter emits register writes to an injected sink; only a fake-MMIO sink
exists here. No physical MMIO, DMA, IRQ handler or game hook is enabled.
See [PS1 sound contract](../docs/PS1_SOUND_CONTRACT.md).

Host check (existing GCC; output is private):

```sh
mkdir -p private/tests
gcc -std=c99 -Wall -Wextra -Werror -pedantic \
  driver/srwf_bgm_core.c driver/test_bgm_core.c -o private/tests/bgm_core_test
private/tests/bgm_core_test
gcc -std=c99 -Wall -Wextra -Werror -pedantic driver/srwf_bgm_core.c \
  driver/srwf_spu_backend.c driver/test_spu_backend.c -o private/tests/spu_backend_test
private/tests/spu_backend_test
```

2026-10-28: host assertions passed, including exact 499999+1us boundary,
tempo change, positive-duration loop, work-budget resume, generation cancellation,
invalid replacement preservation, sample-range rejection and voice exhaustion.
Address/undefined sanitizer run also passed with `ASAN_OPTIONS=detect_leaks=0`;
LeakSanitizer itself cannot operate under this environment's ptrace, so leak
checking is not claimed (the core performs no allocation).

Existing Zig 0.16.0 cross-compile check:

```sh
ZIG_LOCAL_CACHE_DIR="$PWD/private/zig-cache" \
ZIG_GLOBAL_CACHE_DIR="$PWD/private/zig-global-cache" \
"$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float \
  -std=c99 -Wall -Wextra -Werror -ffreestanding -O2 -fno-sanitize=all \
  -fno-stack-protector -fno-pic -mno-abicalls \
  -c driver/srwf_bgm_core.c -o private/tests/bgm_core_mips1.o
readelf -h private/tests/bgm_core_mips1.o
readelf -sW private/tests/bgm_core_mips1.o
```

Result: ELF32 little-endian MIPS R3000, `mips1`, no named
undefined symbols. Compiler warns MIPS-I support is experimental and warns
about small-data/ABI options. This is an object-file portability check only;
no link address, game placement, cycle bound or CPU execution is established.

Contract:
- Caller initializes once with `bgm_init`, then supplies immutable event/sample
  arrays whose lifetime includes all playback and callbacks.
- Caller must prove exclusive reservation of voice mask and sound RAM with the
  original game before connecting hardware. Test masks are NOT game allocations.
- API/callbacks are single-threaded and non-reentrant. IRQ/foreground integration
  must serialize operations; cancellation generation alone is not a lock.
- Note identity is an opaque 16-bit ID, not pitch. The adapter indexes a bounded
  note-parameter table with that ID. Parameters are explicitly chosen SPU pitch,
  ADSR and fixed positive left/right volumes, not raw SCSP register values.
  Sample decoding, source ADSR/pitch/volume translation and voice stealing remain
  converter/integration responsibilities.
- Repeated identity retriggers its owned voice. No available voice returns
  `BGM_NO_VOICE` without advancing that event; caller must stop or explicitly
  resolve exhaustion. It must not silently treat this as successful playback.
- Tempo is microseconds per quarter. Time is accumulated as integer
  microseconds × PPQN, with no truncation between calls. Tick differences use
  the tempo active before the event. Loop jumps are explicit, backward, and
  positive-duration; tempo carries across the jump unless a target tempo event
  restores it. Existing ringing notes also carry unless explicit OFF events
  release them. Converter must encode the source loop semantics, not assume
  this behavior matches a source driver.
- `BGM_MORE` preserves pending time and resumes with elapsed_us=0. Overflow is
  rejected without adding time. Stale generation calls do nothing. Replacement
  validates completely before releasing the previous generation's active voices.
- Stop/end release only voices both owned and activated by this core. There are
  no global key-off, global reset, or writes to unowned voices.

## Already-uploaded-bank SPU adapter

`srwf_spu_backend.*` validates note/sample identity and reservation bounds before
emitting seven per-voice parameter writes followed by single-bit KON. KOF is
single-bit and restricted to an owned voice activated by this adapter. Invalid
ON propagates an error through the scheduler; it is not silent playback success.
The 16-bit sink receives physical register addresses, not host pointers. There
is intentionally no volatile-pointer hardware implementation yet.

Register references: [PSX-SPX SPU](https://psx-spx.consoledev.net/soundprocessingunitspu/),
checked 2026-10-28. SSA/LSAX use address/8; each voice occupies 16 bytes. KON/KOF
are write-only masks split at voice 16. Pitch is 14-bit. The adapter does not
touch ENVX, global volume, noise, pitch modulation, reverb, IRQ or transfer control.

Additional caller obligations before real hardware use:
- The exact sample bytes are already uploaded and reserved; no DMA loader exists.
- ADPCM flags must terminate or loop within the validated sample. Address checks
  alone do not constrain malicious/malformed ADPCM playback.
- Original engine must not reuse the reserved voices/RAM, and owned voices must
  already have compatible noise/pitch-modulation/reverb settings. This adapter
  deliberately cannot clear global masks on the caller's behalf.
- Sink must serialize device writes and implement required SPU timing, including
  KEY OFF/ON interaction and retrigger spacing. Fake-MMIO tests prove neither.
- KEY OFF starts release, not instantaneous silence. Voice and sample RAM leases
  must remain reserved until hardware release/retirement is proven, even after
  scheduler stop. No original-engine lease-release callback is provided.
- Initialize adapter only when fresh/stopped; its active mask is local state,
  not evidence of original engine ownership. Do not replace its table during use.

Acceptance still requires source-song identity, converted instruments/events,
actual game allocator agreement, SPU register backend, MIPS integration, SE/voice
coexistence and timing/performance measurements. Host tests establish none of
those game-runtime properties.
