# PSF single-voice transaction: static ABI and epoch hooks

2026-10-28. **Proposed native integration contract, not an activated hook or
proof of in-game safety.** Original identity/address conversion follows
[PS1_SOUND_CONTRACT](PS1_SOUND_CONTRACT.md). No media bytes changed.
`tools/ps1_analysis_voice_transaction.py` verifies the original SHA and records
region hashes/direct JAL sites in a private report.

## Native call and commit order

`_SsVmKeyOn` at `0x800fea48` takes O32 arguments:
`a0=packed owner (slot low byte, SEP high byte), a1=VAB, a2=program, a3=key,
caller sp+16=velocity, sp+20=pan`. It returns a voice bitmask, zero/no tone, or
`-1` on allocation failure. The context's channel field affects gain; a packed
owner is not a MIDI channel. Restrict initial custom calls to one matching normal
VAB tone per key. Layered failure can allocate voices before returning `-1`;
the return value alone is not a rollback log.

The sole direct call to `_SsVmAlloc` (`0x800ff238`) in this EXE is
`0x800feca0`, inside KeyOn. Successful allocation converges at
`0x800ff4c0`: `jr ra`, delay instruction `andi v0,t3,0xff`. It returns a voice
index, with failure index outside the configured count. KeyOn then writes voice
state=1, owner/VAB/program/key, sample/ADSR shadows and pending KON. Noise setup
also follows this allocation path, but custom trial tones must not select noise.
Direct JAL scanning is evidence about this EXE, not proof about indirect/overlay
code or raw hardware accesses.

`SsSeqCalledTbyT` checks and sets lock `0x801501ec`, calls Flush at
`0x800fa9bc`, then runs original SEQ events. At `0x800fabb0`–`0x800fabb4` it
clears that lock before restoring registers. A scheduler transaction after the
original SEQ work and before this unlock would queue for the **next** normal
Flush. It must not add an extra global Flush as an assumed shortcut.

Flush order (`0x800fe070`–`0x800fe11c`):
1. KOF from halfwords `0x80151188/0x8015118a`.
2. KON from halfwords `0x80150a80/0x80150a82`.
3. Full reverb mask from `0x80150a84/0x80150a86`.
4. Noise mask from `0x80150a88/0x80150a8a`.
5. Clear pending KOF, KON and noise masks. Reverb shadow is retained.

## ABA protection: necessary hook, not owner-tuple guessing

An owner/VAB/program/key tuple can repeat after a voice is stolen and reused.
Comparing that tuple plus state=1 cannot identify the same note instance.

Proposed minimum observation points:
- Every successful allocator exit increments `epoch[voice]` and invalidates its
  previous software lease **before** returning the index to native KeyOn.
  Preserve the original return index and all live registers/ABI obligations.
- `_SsVmInit` entry `0x800fe658` increments a global engine epoch and invalidates
  all leases before rebuilding native state. Loader/SEQ lifecycle cancellation
  separately increments the custom track generation before VAB retirement.
- Each token stores `(engine_epoch, track_generation, voice, allocation_epoch,
  note_id, owner, VAB, program, key)`. Counter wrap is a fail-stop/invalidate-all
  event, not silent reuse.

The allocator hook should also log allocations belonging to the active custom
transaction, so partial native failure can retire only the epochs it just
obtained. Validation requires observing actual SE/noise allocation and all native
initialization paths. An unobserved direct KON/reassignment path would break this
contract; do not claim the current shadow-only adapter already solves ABA.

## Exact owned normal-voice release

Native `0x800ffe68` uses selected voice halfword `0x801512a0`; it does **not**
take a voice index argument. It clears that voice's record state, tone and base
pitch, ORs its bit into pending KOF and suppresses pending KON.
However its KON suppression uses the **entire accumulated pending KOF mask**.
Calling it blindly does not satisfy a stronger requirement that every foreign
pending bit remain byte-for-byte unchanged.

A strictly isolated equivalent transaction for a validated normal voice `v` is:

```
verify token epochs + state + owner/VAB/program/key while serialized
record = 0x80150a90 + 54*v
write8(record + 29, 0)                 // native allocation state
write16(record + 0, 0)              // native tone field
write16(record + 4, 0)              // native base pitch
pending_KOF[word(v)] |= bit(v)
pending_KON[word(v)] &= ~bit(v)
invalidate this software lease
```

Here `word(v)` selects low16 or high8; no out-of-range bits are touched. Do not
change reverb shadow on release: native release retains its send during the tail.
Do not call broad `_SsVmKeyOff(owner,VAB,program,key)`, which iterates all matching
voices. Do not use `SpuSetKeyOn` directly, reset native globals, clear foreign
masks, or free the sample bank merely because KOF was queued. Source sample data
must remain valid through actual tail retirement or proven voice reassignment.

This own-bit equivalent intentionally leaves any pre-existing foreign KON/KOF
conflict untouched. If such a conflict violates a native invariant, fail the
trial rather than repairing foreign state opportunistically.

## Callable wrapper shape and serialization gates

Suggested native-facing operations (not yet linked into the game):

- `tx_on(owner,vab,program,key,velocity,pan,desired,&token)`: within one verified
  sound serialization domain, establish a transaction allocation log, call
  native KeyOn, require exactly one allocated current epoch and matching return
  bit, verify native record, override that owned shadow before Flush, then issue
  token. Failure retires only logged current epochs, never guessed masks.
- `tx_off(token)`: check token, apply the isolated release above, invalidate token.
- `tx_update(token,desired)`: recheck epoch and native fields before every shadow
  update; stale tokens perform no register or native-record writes.

The existing tick lock only blocks reentry into the tick routine. It does not
by itself prove that a native KeyOn running in another context cannot have been
interrupted with global scratch half-written. Do not wrap a nested native call
by simply setting that lock. Establish that the proposed tick-tail hook cannot
interrupt another VM transaction, or add a separately audited outer-VM busy
observation/defer rule. Preserve the caller's interrupt state; never unconditionally
enable interrupts on return. No file I/O, allocation or waiting inside the audio
transaction. Main-thread control requests should be queued to the sound domain.

Before activation: prove hook coverage and resident code/data lifetime, check
expected original instructions/hashes immediately before patching, validate
MIPS delay-slot/register preservation, and exercise same-tuple reuse, native SE
steal, partial failure, queued-on then off before Flush, shutdown/reinit, and
stale-token updates. The existing host-only `svs` tests remain useful but are not
substitutes for these native observations.


## Bounded staging-bank simplification

Native tone selection `0x80100f98` tests inclusive key bounds at tone bytes6/7
and returns every matching tone. There is no additional velocity-layer condition
in this selector. The staging writer rejects overlapping inclusive key ranges
within each program; a readback audit of the generated VH confirms **all1712
trial notes match exactly one tone**, with sample IDs1..21 (neither zero nor noise
sentinel255). Thus the representative trial can impose exactly-one-tone as a
checked invariant, rather than implement general multilayer rollback now.

With one match, allocation failure at `0x800fecbc` branches directly to
`0x800fef54` (return mask -1), before voice state/owner/shadow/KON mutation.
Allocator failure branches from `0x800ff3f0` to its return, skipping age/priority
updates. VM temporary globals are still changed by preparation, including the
selected-voice temporary in the branch delay slot; do not claim the entire native
call is side-effect-free. A validated failure requires no newly allocated voice
rollback in this constrained case. Zero match is a separate validation failure.

On **success**, native allocation may legitimately steal another voice according
to its priority/age logic and updates age bookkeeping for other unreserved voices.
Calling the original allocator does not guarantee preservation of every SE tail.
The trial must measure this behavior under SE/voice load; epoch invalidation
prevents stale custom writes after reuse, but does not prevent native stealing.
The bank hash/key ranges and non-noise condition must be revalidated whenever the
converted bank changes. Reentrant execution or more than one selected tone voids
this simplification and is grounds to refuse the bounded transaction.

## Native CPU critical section and reachable note dispatch (2026-10-28)

Original executable exposes BIOS SYS(1) at RAM `0x8010f68c` (raw
`0x0ffe8c`) and SYS(2) at `0x8010f69c` (raw `0x0ffe9c`). Each is a
16-byte leaf stub: load syscall selector into a0, syscall, return, delay nop.
The source audit emits exact SHA-256 guards for both regions. They are not OS
operations: these are the emulated game's own R3000 BIOS calls.

[BIOS syscall contract](https://psx-spx.consoledev.net/kernelbios/#sys01h-entercriticalsection-syscall-with-r401h)
identifies SYS(1) as disabling interrupt-enable bits and returning whether both
were previously enabled; SYS(2) enables them unconditionally. A bounded wrapper
must save SYS(1)'s return and invoke SYS(2) only if that return was 1. Calling
Exit unconditionally from a sound interrupt would wrongly enable interrupts.
This conditional idiom preserves normal fully-enabled/already-disabled states;
it does not promise exact preservation of exotic partially enabled SR masks.
If exact arbitrary SR restoration is required, capture/restore the relevant
CPU state explicitly rather than treating the BIOS return as an SR snapshot.

The guarded native transaction can therefore enter critical, check lease and
owner, allocate/observe/apply or retire, and conditionally exit. Its critical
body must be bounded and contain no file I/O, DMA wait, or arbitrary callbacks.
There is no need to invoke a second global Flush: pending masks are consumed
by the normal tick. If an immediate Flush is proposed, it also commits foreign
pending work and requires separate justification.

**Preemption caveat:** disabling IRQs after entry does not undo a main-thread
VM call already interrupted halfway through shared scratch-state preparation.
Either run the custom transaction from a safe main-loop point under critical,
or guard original VM entry-to-exit as well (or observe/defer when original VM
is in flight). The tick's cooperative lock alone does not establish this.

Direct calls to `_SsVmKeyOn` are exactly:
- `0x800f98cc`, inside `_SsNoteOn` (`0x800f9838`). SEQ open installs this
  function in RAM callback `0x80150158` at `0x800f79cc..79d4`. `_SsGetSeqData`
  reads it at `0x800fb370` or `0x800fb4b8`, then invokes it via `jalr` at
  `0x800fb4c0`. Thus a direct-call-only graph would incorrectly call it unused.
- `0x800ff1e0`, inside `_SsVmSeKeyOn` (`0x800ff10c`). This utility hardcodes
  packed owner **0x21**, not a valid custom SEQ slot 0..4. No direct J/JAL or
  literal function pointer to this utility was found in this executable.
  This is not proof that overlays or computed pointers cannot reach it.

Tick callback `SsSeqCalledTbyT` is stored at `0x8012d544`; timer/VBlank setup
`0x800fa7f0..878` registers it or wrapper `0x800fa924`/`0x800fa8d8` under the
same native BIOS critical APIs. Wrapper `0x800fa924` calls the callback through
`jalr` at `0x800fa954`. The event-driven note path is therefore identified;
absence of all main-thread sound mutations is **not** established by these
note-on callers alone. Stop/reset/VAB and utility operations remain in the
observer coverage contract.

## Narrow composed-guard theorem (examined PSF executable)

The permission predicate for **every custom native write** is the conjunction
`svl_owned(token) && svs_owned(generation, voice, note)`, evaluated in the same
critical section as that write. Neither check alone is sufficient. Within the
examined executable's direct-call paths, observing every successful allocator
exit prevents same-tuple ABA without requiring an observer at every release:

- The identified live-state assignment is `0x800fece4` (`state=1`), dominated by
  the successful allocator call `0x800feca0` and returned-index check
  `0x800fecb8..0x800fecc0`. The subsequent owner/VAB/program/key writes belong to
  this same KeyOn. Claim a new lease only after the complete KeyOn returns.
- `_SsVmInit` sets state0 and owner`FFFF`. The bulk utility `0x800fc1c8`, called
  directly from game code`0x80054afc`, writes owner`00FF` before releasing the
  unreserved voice. Both owner constants are outside the trial's allowed0..4.
- Normal release`0x800ffe68`, direct-reset`0x800ffe28`, and Flush's indirect
  state clear`0x800fde54` produce state0. The live-record predicate rejects them
  immediately even if their software lease metadata has not been revoked.
- Noise setup`0x800ff858` gives its selected voice state2, also rejected. Its
  other-voice `state &= 1` at`0x800ffc94` cannot resurrect an invalid state within
  the **known-state invariant `{0,1,2}`**: 0→0, 1→1, 2→0. Its sole found direct
  caller`0x800fef18` follows the same allocator. KeyOnNow`0x800fff38` similarly
  has the post-allocation direct caller`0x800fef34`.

Thus no resurrection counterexample exists among these examined paths. Release,
Flush-retirement and bulk-reset observer hooks are useful cancellation/diagnostic
defense-in-depth, not additional logical prerequisites for this *conditional*
ABA theorem. Engine initialization and custom track-generation cancellation
remain lifecycle barriers; this theorem does not justify retaining leases or
sample addresses through VAB replacement.

The finite proof assumptions must remain visible:
1. No reachable unexamined writer creates state3 or another odd non1 state;
   noise's AND1 could convert such a state back to1.
2. No indirect/overlay/external writer restores a live matching tuple or enters
   KeyOnNow without the observed allocation. Literal immediate scanning and
   direct JAL cross-references do not prove that negative globally.
3. Every successful original allocation, including foreign SE allocations, is
   observed before any custom guard/write can interleave. An exit hook after
   mutations is only safe with that atomicity. The tick busy flag alone does
   not prove it; preserve the caller's actual interrupt/critical-section state.
4. All custom paths use the composed guard, never bare `svl_owned`. Missed release
   notification can leave `svl` metadata valid while `svs` correctly rejects the
   dead native record.

`tools/ss_analysis_ps1_mutations.py` records guarded original ranges and xrefs in
`private/psf_mutation_coverage.json`. This is a bounded static theorem, not an
installed hook or native interrupt/SE-load test. The standalone lease host tests
exercise the stronger notify-every-mutation profile; native composition still
requires the above checks and actual transaction tests.

## Smallest original-player hardware diagnostic (format preparation only)

`tools/ps1_analysis_one_note_seq.py` builds a self-authored, 40-byte aligned SEQ:
version1, PPQN96, tempo500000, program0/channel0, volume127, centered pan,
key60/velocity64, gate96ticks and one further quarter before end. SEQ's FF2F
has **no SMF length byte**. Parser roundtrip passes. Original init reads version
at+7, PPQN+8..9 and tempo+10..12 (`0x800f9b18..bf0`). End padding aligns VH.
This would test the stock player plus a **separately prepared diagnostic VAB**,
not replace the planned source-aware full-song custom scheduler.

Source event400 is program6/channel9/key60/velocity64/sample12 (one-based
VAB sample13), planned compensated PS pitch610 (`0x0262`), approximate mapped
ADSR words10239/53162 (`0x27ff/0xcfaa`, latest fit). These are conversion-plan values,
not measured PS1 output. Existing 26-program staging VAB uses neutral pitch
and representative envelopes; feeding this note to that bank unchanged does
**not** reproduce the intended test. A diagnostic tone must set a proven
center/shift mapping or use a guarded post-KeyOn shadow override. Do not claim
the format-only note is an audio-fidelity comparison.

F archive uses 80 relative start/end pairs (640-byte directory); record word0
points from itself to VH, word1 points from itself to VB, SEQ starts at+8.
Preflight preserves a caller-supplied extent and enforces header<48KiB; it does
not emit modified archives. No known-early BGM record ID has yet been positively
identified by a loader request trace. Do not select record0 merely because it
is first, or infer an ID from sound-test numbering. Container extent and VAB
logical sample lengths must remain distinct when padding a diagnostic record.

## Concrete tail dispatcher trampoline

The executable has **no** site after current SEQ processing but before the same
normal Flush: Flush runs at `0x800fa9bc`, SEQ work follows, and unlock is at
`0x800fabb0`. Retain this original ordering rather than silently moving Flush.
Hooking tail `0x800fabb0` dispatches custom events after native events with busy
still1; all queued events reach the **next** ordinary Flush, matching native
SEQ latency. Early no-slots branch `0x800fa9d0` also reaches this hook. Reentrant
busy branch `0x800fa9ac` jumps directly to `0x800fabb8`, correctly skipping it.

`driver/srwf_native_tick_tail.S` is an uninstalled 48-byte MIPS-I trampoline,
compiled successfully with existing Zig (`-target mipsel-freestanding
-mcpu=mips1 -msoft-float -mno-abicalls -fno-pic`). Replace only guarded8bytes
at fabb0 with J trampoline/NOP; link address must remain in the same 256MiB
jump region. Trampoline allocates32bytes (16-byte outgoing argument area),
preserves GP/RA, calls O32 `srwf_native_tick_dispatch(void)`, then replays the
original two busy-unlock instructions and jumps to original epilogue fabb8.
Callee-saved registers must obey O32; dispatch must not block or throw. Original
56-byte tick frame and saved caller RA remain untouched. The hook is neither
linked into a game nor written to any original executable.

Flush traverses per-voice records/shadows/dirty masks and global pending masks;
it does not consume the prior note's selected-voice scratch as a continuation.
Do not restore whole voice/global blocks after dispatch: that would erase newly
queued notes and other native work. Any temporary edits to a foreign SEQ
context are prohibited. For the custom open-but-not-playing SEQ context,
change only its own channel/program/pan/volume fields intentionally; if current
channel+0x17 is temporarily selected for `_SsVmKeyOn`, restore the prior byte
when the transaction ends. Preserve engine configuration (voice count,
reserved masks, callback tables), unrelated contexts and pending bits. This
uses the existing tick's serialization assumptions; it is not proof against
unknown externally reentrant VM callers. Apply the CPU critical wrapper to the
bounded dispatch where needed without introducing a new IRQ source.

## Linkable low-level native voice wrapper

`driver/srwf_native_voice.{h,c}` composes original KeyOn callbacks, the allocation
observer, epoch lease and shadow guards. Bind only after the custom SEQ is opened
(flags0, matching VAB), shared epoch/shadow contexts have the same session, and
previous audio is safely retired. The observer context is process-global and
must be bound once before activating its hook; do not silently reset/rebind it
while leases exist. Supplied SEQ context spans at least0xb0 bytes.

`snv_note_on` prevalidates parameters, enters the original CPU critical section,
snapshots epochs, temporarily selects own channel0 with volume127, calls native
KeyOn, and restores those two context fields. A single-bit mask plus a changed
allocation epoch and matching owner/VAB/program/key are required before claiming
and applying desired registers. Tone single-match validation remains a package
precondition. `snv_note_off`/`snv_apply` perform composed lease+record guards under
the same critical API. No global reverb/reset/Flush call is added.

Return0 means queued success; +1 means allocator exhaustion on note-on or a
stale stolen/retired lease on update/off. Negative means invalid state/config;
-2 specifically means unexpected post-native-allocation state: native writes
may already exist, so the binding faults and **does not blindly roll back**.
Further new notes are refused, while already verifiable leases may be retired.
This is not a claim that original allocation never steals an SE voice.

`driver/srwf_native_alloc_exit.S` replaces only guarded exit ff4c0..ff4c7.
It saves caller scratch/GP/RA and HI/LO in104 stack bytes, checks returned index
against positive configured voice count and24, invokes the epoch observer, then
restores and executes the original `jr ra / andi v0,t3,255`. Failure indices do
not become allocations. This is after allocator age updates but before caller
ownership writes. Direct invalidation-only paths still require the previously
documented composed-guard theorem/coverage scope; the hook is not universal
proof of arbitrary computed reassignments.

Host fake-native tests (`test_native_voice.c`) passed ASAN+UBSAN: nested-disabled
critical return does not enable IRQs; context selection is restored; owned stop
preserves foreign pending bits; identical-tuple reallocation invalidates stale
updates; exhaustion does not touch records; missing allocation observation
faults without foreign rollback. Existing Zig MIPS-I compile succeeds with no
libc unresolved dependencies: wrapper text2856 bytes, global BSS4 bytes, alloc
exit248 bytes. Link-time placement and target runtime remain separate gates.
