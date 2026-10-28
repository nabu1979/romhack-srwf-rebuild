# Isolated PS1 release-tail update guard

Verified 2026-10-28. This extension is **not installed in production**:
[`srwf_release_tail.h`](../driver/srwf_release_tail.h),
[`srwf_release_tail.c`](../driver/srwf_release_tail.c).
It does not change the accepted trial, allocate new voices, preserve a foreign
voice against native stealing, or claim audible Saturn equivalence.

## Why a separate guard is required

Existing `sov_stop_locked` intentionally invalidates the live lease and clears
native state+29, tone+0 and base pitch+4. `svs_owned` requires state1, so retaining
only the caller's `live` flag is neither sufficient nor safe. A released record
may remain state0 while the hardware envelope continues, and the allocator may
reuse it immediately. Owner/program/key tuples alone do not defeat ABA.

`srt_stop_capture_locked` accepts an existing valid composed live token, invokes
the unchanged own-bit stop, then captures the resulting epoch, session, note,
context/backing-memory identities and the complete 54-byte native record, in
one caller-held critical section. It cannot reacquire an arbitrary released
record. `srt_apply_locked` requires all of these unchanged, inactive/unleased
software state, invalidated live shadow lease, zero native state/tone/basepitch,
no native auto-volume/pitch callbacks, and no pending KON for that voice.

On success it writes only shadow left/right/pitch and ORs dirty bits0x05. It
never rewrites ADSR, native record fields, KOF/KON, reverb, sample addresses or
foreign voices. A mismatch rejects all writes. Existing original Flush performs
the actual register writes; no extra Flush is called by the extension.

The full-record equality is intentionally conservative: unrelated allocator age
bookkeeping can invalidate an otherwise sounding tail. This is a safe false
negative, not a promise to track every release tail. The token does not assert
that a tail is still audible or finished, and must never authorize sample-bank
retirement. Session changes and original engine reinitialization must invalidate
all contexts. Source Saturn slot semantics and PS1 permission checks are separate.

## Required coverage / unresolved conditions

Every new assignment or KON must pass the observed allocator, and observer,
original allocation, guard and writes must share proven serialization. The
existing examined-executable creation-path theorem is bounded; unobserved raw
KON, indirect entry into activation helpers, record restoration, overlays and
native reentrancy remain exclusions. This extension does not resolve them.
No production activation is warranted merely by passing the fixture.

Host tests cover 24 voice positions, each of 54 record-byte mutations, preserved
foreign records/shadows/dirty/masks, identical-record ABA after assignment and
release, callback conflicts, context/session changes, poisoned epochs and
pending KON. Run:

```sh
gcc -std=c99 -Wall -Wextra -Werror -pedantic \
  -fsanitize=address,undefined -fno-omit-frame-pointer \
  driver/srwf_release_tail.c driver/srwf_owned_voice.c \
  driver/srwf_voice_shadow.c driver/srwf_voice_lease.c \
  driver/test_release_tail.c -o /tmp/test_srt
ASAN_OPTIONS=detect_leaks=0 /tmp/test_srt
```

## Original-instruction boundary verification

The private existing `verify_psf_native_keyon` / `verify_psf_reverb_contract`
harnesses execute original PS1 instructions with explicit CD/SPU stubs. The new
[`verify_release_tail_native.py`](../tools/verify_release_tail_native.py) loads
an isolated MIPS1 ELF containing the actual extension and
[`test_release_tail_native_probe.c`](../driver/test_release_tail_native_probe.c)
into unused **fixture** RAM, redirects the existing allocator observer to the
fixture context, then runs original KeyOn, the new compiled capture/apply, and
original Flush. It does not alter a game image or deploy a patch.

Observed result:
- original KeyOn: 1,429 modeled instructions, voice0 allocation observed;
- compiled own-stop/capture: 1,776 instructions, success;
- compiled tail apply: 734 instructions, success;
- original Flush: 3,251 instructions, success;
- voice0 MMIO: pitch610 at1F801C04, left100 at1F801C00, right200 at1F801C02;
  **no ADSR write**;
- same-tuple original reallocation: previous tail update rejects with no writes;
- original SE owner0x21/VAB0 reallocation also invalidates the old tail; stale
  apply rejects without changing the foreign SE records or pending state;
- records and foreign shadows/dirty/masks unchanged by tail apply.

Instruction counts are model execution counts, not CPU-cycle estimates. Candidate
voice mask is narrowed only in the private fixture. Fake MMIO cannot establish
audible tail behavior, hardware timing or native interrupt coverage. A separate
original normal-release check also confirmed the expected record-only clear,
and original same-tuple reallocation advanced its real observer epoch.

Build using the already available approved Zig compiler, never install one as
part of this check. `ZIG` must name that existing compiler. Existing private
native-load assets are prerequisites; missing inputs are a blocker, not grounds
to regenerate/upload media.

```sh
mkdir -p private/release_tail_probe
export ZIG_LOCAL_CACHE_DIR="$PWD/private/zig-cache"
export ZIG_GLOBAL_CACHE_DIR="$PWD/private/zig-global-cache"
cat > private/release_tail_probe/probe.ld <<'EOF'
ENTRY(probe_init)
SECTIONS { . = 0x80380000; .text : { *(.text*) } .rodata : { *(.rodata*) }
.data : { *(.data*) } . = ALIGN(16); .bss : { *(.bss*) *(COMMON) }
/DISCARD/ : { *(.eh_frame*) *(.pdr*) *(.comment*) *(.MIPS.abiflags*) *(.reginfo*) } }
EOF
for name in srwf_release_tail srwf_voice_lease srwf_voice_shadow srwf_owned_voice srwf_freestanding test_release_tail_native_probe; do
 "$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float \
  -ffreestanding -fno-builtin -fno-stack-protector -Os -G0 -mno-abicalls \
  -fno-pic -fno-unwind-tables -fno-asynchronous-unwind-tables -Idriver \
  -c "driver/$name.c" -o "private/release_tail_probe/$name.o"
done
"$ZIG" cc -target mipsel-freestanding -mcpu=mips1 -msoft-float -nostdlib \
 -Wl,-e,probe_init -Wl,-T,private/release_tail_probe/probe.ld \
 private/release_tail_probe/srwf_release_tail.o \
 private/release_tail_probe/srwf_voice_lease.o \
 private/release_tail_probe/srwf_voice_shadow.o \
 private/release_tail_probe/srwf_owned_voice.o \
 private/release_tail_probe/srwf_freestanding.o \
 private/release_tail_probe/test_release_tail_native_probe.o \
 -o private/release_tail_probe/probe.elf
nm -n private/release_tail_probe/probe.elf > private/release_tail_probe/symbols.txt
python tools/verify_release_tail_native.py
```

Extension object `size` total1512 bytes, no data/bss; linked probe has no unresolved
symbols. Probe result stays in `private/release_tail_probe/result.json`.
