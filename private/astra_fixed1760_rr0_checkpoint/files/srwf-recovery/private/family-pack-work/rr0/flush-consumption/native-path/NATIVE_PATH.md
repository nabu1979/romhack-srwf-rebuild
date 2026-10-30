# Exact ordinary Flush consumption producer — native path evidence

2026-10-30 UTC. Local unconnected work, not runtime/media/production adoption.

## Useful result

An authenticated **final-mask tap plus bounded in-exclusion consumption poll**
closes the stale-ENDX/overwritten-pending-KON gap without claiming a universal
writer census or introducing any timer/IRQ subsystem.

1. At ordinary callsite `0x800FA9BC`, enter the existing native exclusion, call
   original Flush `0x800FDCC8` exactly once, and retain exclusion through poll.
2. Observe the exact final low24 KON argument at its internal helper callsite
   `0x800FE0A8 -> 0x800FE478`. Keep caller delay-slot OR untouched. Authenticate
   direct mode `*(u32*)0x8012D0A8 & 1 == 0` and native SPU base pointer
   `*(u32*)0x8012CFDC == 0x1F801C00` **at this inner tap**, not just before Flush.
   A local ABI-preserving wrapper may record this a1, then call original helper
   exactly once. Own bit absent is not an onset witness.
3. Original direct helper writes KON low at `0x800FE550` and high at
   `0x800FE558` (branch delay), once each. No later KON write/callback exists
   through Flush return. Synchronize samples with a read-only ENDX read, then
   read hardware pending KON. Hardware KON reads alone do **not** synchronize.
4. If an emitted current-owned bit is now zero, it was consumed: no intervening
   CPU writer is possible in this bounded authenticated exclusion window, and
   pinned SPU consumer is the remaining clearing path. This works even if the
   first observed pending value is already zero. Do not require a preceding1.
5. Bound the poll by an explicit iteration budget. On timeout, absent emission,
   qualification/ownership failure, hold/fail closed; never fabricate natural
   completion or let a stopped timer hang explicit force. Start the conservative
   >=8-sample warmup from a fresh stamp **after** this consumption observation.
   ENDX then additionally requires the existing exact token, sample/bank,
   trigger, native-release and acknowledgement guards.

This is a local adapter contract. The parent owns implementation, lifecycle
integration, compiled instruction tests and any later runtime acceptance.

## Original native instruction facts

Original F SHA256:
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.

- Ordinary native tick sets busy at `0x800FA9B8`, calls Flush at `0x800FA9BC`,
  and only then does score work. The existing custom tail runs later. Busy is
  not by itself IRQ exclusion; use the existing enter/exit contract.
- Flush first filters KON against pending KOF (`0x800FDE74..0x800FDEB4`).
- Per-voice native automatic callbacks at `0x800FDEDC` and `0x800FDF08` run
  **before** the final KON helper. Thus an outer pre-Flush mask snapshot is not
  an exact emission observation. The synthetic callback test demonstrates this
  distinction without claiming that arbitrary callbacks are supported.
- Native KOFF helper(a0=0) is called at `0x800FE088`; KON helper(a0=1) at
  `0x800FE0A8`. In direct mode each writes both halves unconditionally,
  including zero halves. KON is replacement, not OR, in pinned SPU source.
- After KON, Flush calls only EON/noise helpers (`0x800FE448`, `0x800FE158`)
  then clears its RAM masks and returns. These helpers do not write KON.
- Main-image direct JAL census finds helper `0x800FE478` only at those two
  Flush callsites. Another original Flush caller is native initialization
  `0x800FE970`. A separate SPU initialization path writes all KON bits at
  `0x800F64B0/B8`; initialization invalidates the adapter's run/ownership domain.
  This is **not** an arbitrary indirect/overlay writer proof.
- An empty synthetic fixture executes1602 instructions per Flush, with KON low
  at instruction1439 and high1441. Two back-to-back calls have same-half gaps1602.
  This suggests ordinary successive calls are already long enough for the
  every-other-sample consumer at CPU100%, but is not an exhaustive reachable
  CFG/cycle proof and is not used as the consumption certificate.
- Existing `srwf_psf_enter_critical` checks COP0 status0x401, returns0 if already
  masked, else calls BIOS disable syscall `0x8010F68C`. Exit `0x8010F69C` only
  when enter returned1. Bounded polling must not accidentally unmask a callback.

## Pinned SPU semantics

Local `../../private-official-source/spu.cpp`, pinned revision `dd4a0eb77`,
SHA256 `275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`:

- 793..797: KON reads return stored pending halves without synchronization.
- 823..829: ENDX reads generate pending samples first, then return ENDX halves.
- 948..964: each KON half write generates pending samples, then replaces its half.
- 2706..2727: every second sample consumes/clears pending masks and applies KON.
- 2185..2192: first KeyOn-delay sample clears ENDX; KeyOn delay begins at4.

An emitted onset erased by a later same-half store can leave stale ENDX1 even
after arbitrary elapsed samples. Therefore elapsed warmup **alone** never
repairs missing consumption provenance.

## Reproduction and scope

```sh
python srwf-recovery/private/family-pack-work/rr0/flush-consumption/native-path/test_native_flush.py
```

Seven groups pass. Actual authenticated native Flush instructions run against
synthetic RAM/MMIO for all24 voices, KOF filtering, callback mutation, deferred
mode and wrong-base refusal. An explicit source-semantics SPU event oracle tests
36,864 all-voice/phase consume witnesses and36,840 same-half overwrite adversaries.
The adversarial competing writer is **not asserted reachable** in supported F.
Instruction counts and supplied oracle ticks are not emulator measurements,
hardware latency, WCET, audible quality or full-song acceptance. No ROM/game
bytes, live RAM/state or audio are exported; no GUI/install/upload occurs.

## Force/KOFF and bank lifetime addendum

The same generic final-mask tap works for KOFF at `0x800FE088`, preimage
JAL `0x0C03F91E`, preserved delay-slot OR `0x00A22825`. Actual direct stores are
`0x800FE60C/0x800FE610`, low/high respectively. All24 native instruction cases
verify exact KOFF argument, stores and RAM pending clear. Record kind0 separately
from kind1; KOFF then KON in the same sample means KON wins, so force requires
its own pending KON absent and unchanged captured post-stop `srt_token`.

**KOFF consumed + ENVX0 is not immediately bank-safe.** If cancellation follows
KON during its four-sample delay, KeyOff changes phase to Release without clearing
that delay. ENVX is0 throughout the delay. After it elapses SampleVoice fetches an
ADPCM block *before* TickADSR transitions Release0 to Off. The bank must remain
pinned across that fetch. At least8 conservatively elapsed samples after exact
KOFF consumption covers max4 remaining delay plus the first Release tick;
a synchronized ENVX0 then supplies the additional zero-envelope condition.
Stopped/unqualified timer means retain the bank and return a bounded unsuccessful
Close/force result, not hang and not fabricate successful bank retirement.

This no-read certificate additionally requires SPUCNT.irq9_enable disabled
(bit6). `SampleVoice` returns early for Off only when IRQ9 is disabled; with IRQ9
an Off voice can keep fetching ADPCM. Original SPU initialization writes0xC000,
which disables it, but configuration/run qualification must enforce this and
invalidate changes. No IRQ mode write is proposed. Per-voice ENVX read at
`0x1F801C0C+16*voice` synchronizes when voice is On/pending KON/IRQ9; synchronizing
via ENDX first avoids relying on that conditional read behavior.

Two extra oracle/native groups cover all24 KOFF emissions, the ENVX0/delay
counterexample and Off+IRQ9 ADPCM access. Nine groups now pass. These are explicit
source-semantics tests, not live SPU observations or runtime acceptance.

## Independent compiled wrapper ABI regression

`test_wrappers.py` uses the already identity-verified pinned Zig toolchain and
compiles `../rr0_native_wrappers.S` with deliberately adversarial C observer
stubs. These stubs actually overwrite GP, v0/v1 and all normal caller scratch
registers;192 dynamic return checks confirm that the clobbers occurred.

48 combinations cover all24 voices and incoming SP mod8=0/4. Two further cases
execute the actual original ordinary-tick entry with all three scalar JAL hooks
patched locally. Original Flush and native helper instructions execute, rather
than being stubbed. Exact native argument forwarding, v0/v1 outputs, SP/GP and
callee-saved registers pass; native SPU MMIO logs and mutable native RAM are
byte-identical to unpatched reference runs. No interpreted load hazards occur.
Wrapper object contains62 executable words, stub object147; opcode scans pass.

One wrapper defect was fixed: scratch kernel registers k0/k1 became caller
scratch t0/t1. Before outer exclusion acquisition an interrupt/exception handler
may legally clobber reserved k0/k1, so they must not carry the incoming SP.
The saved original SP is now independent of kernel-reserved register semantics.

Reproduce with a **fresh** output directory:

```sh
python srwf-recovery/private/family-pack-work/rr0/flush-consumption/native-path/test_wrappers.py \
  --out /tmp/rr0-wrapper-independent-recheck
```

`wrapper-tests.json` records source/object/toolchain identities and all48 rows.
Toolchain emits its existing MIPS-I experimental/mixed-abicalls metadata warnings;
there are no undefined symbols, opcode/ABI failures or load hazards. The test
uses explicit observer stubs, not the full adapter C bodies. It is instruction
and ABI evidence only, not emulator timing, actual IRQ masking or runtime bank
lifetime acceptance. No source/install/media/GUI/production action occurred.
