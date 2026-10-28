# Trace observation interpretation — 2026-10-28

GUI owner reported standard debugger observations of the actual trace candidate:
count128, armed1; first four records `(site,busy,dispatch,CP0 SR)`:
`(5,1,D4,40000404), (1,0,D5,40000404), (5,1,D5,40000404), (1,0,D6,40000404)`.
This is a colleague's GUI observation, not bytes imported as a RAM dump.

Authenticated original EXE disassembly:
- 800FA980 LW v0,[801501EC] (busy)
- 800FA984 ADDIU v1,zero,1
- 800FA9AC BEQ v0,v1,800FABB8; delay SW s0,16(sp)
- 800FA9B8 SW v1,[801501EC] (set busy1 on successful entry)
- 800FABB0 is successful tail, BEFORE the accepted resident clears busy.

Therefore site5/busy1 is normal lock ownership, NOT a reentrant/bypassed callback.
The initial diagnostic gate accepted busy1 at either site; the first normal tail
armed recording. It did NOT wait for a busy entry. The subsequent observations
match normal entry0 → tail1 → next entry0 and sequential dispatcher counts.
SR low IEc bit is0 at those sample points, but this alone is not an exhaustive
interrupt-safety argument. Count128 alone proves neither reentrant traffic nor
absolute60Hz cadence, missing callbacks, runtime budget, or safe501Hz service.

A local alternative `trace_entry_gate_codegen.py` now arms ONLY at site1 with
busy RAM1. `test_entry_gate.py` passes256 synthetic instruction cases, including
normal tail busy1 remaining unarmed.948B code fits before metadata atB3C0.
No new media generated or runtime observation claimed for this alternative.

## Stop conditions and next useful gate

Current test establishes code identity, normal hook path and no immediate
coldboot audiovisual failure; battle capture is still a separate observation.
Do not repeatedly wait for rare busy entry as a prerequisite to all work.

Next independent engineering gate: a NON-CONNECTED owned-only commit model and
original-Flush comparison. Prove that only still-owned dirty shadow and pending
KON/KOF are consumed, all foreign state is preserved, and the next normal Flush
cannot reapply stale ADSR/KON. Cover new/retrigger/release, same-window on/off,
steal/epoch, stop/pause/close, pending native auto-updates and combined masks.
A passing model is necessary, not sufficient for SPU hardware timing or audible
quality. No global Flush acceleration, minimum-note stretching or new IRQ is
implicitly authorized by the result.

Only after that proof should a timer/IRQ candidate be selected from actual
resource writes and registrar uses in original executable plus relevant loaded
overlays. Empty callback slots in one snapshot do not prove free ownership.
Absolute elapsed cadence and bounded work remain unmeasured; existing dispatcher
counter is a sequence reference, not a high-resolution clock. Do not read timer
MODE registers to obtain these measurements, because reads have side effects.
