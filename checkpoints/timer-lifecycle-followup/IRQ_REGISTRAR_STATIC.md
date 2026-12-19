# F native IRQ registrar and dispatcher: finite static contract

2026-10-28 23:03 UTC. Read-only analysis of local original `SLPS_017.27`, SHA256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`. No device reads, emulator operation, ROM modification or IRQ activation. Addresses refer to authenticated original code; loaded-pointer identities remain runtime guards.

## Actual pointer and table identities

Initial-image globals: `8012EB68 -> 1F801070` (I_STAT), `8012EB6C -> 1F801074` (I_MASK), `8012EB70 -> 1F8010F0`; interface pointer `8012EB64 -> 8012EB44`. IRQ software state starts `8012DADC`; initialized flag at +0, in-dispatch flag +2, eleven callback words at +4, registered software mask at +48 (`8012DB0C`). Callback 6 is `8012DAF8`. The generic registrar does not bounds-check its index: a caller must supply exactly 6, not a root-counter identifier.

## Registrar `80102F68`

Inputs a0=IRQ index, a1=new callback; returns previous callback in v0. Stack frame40 bytes, saves ra/s0..s4. Same callback returns immediately; initialized flag zero also returns without registration. A successful caller must validate the resulting slot, not merely interpret returned null as success.

For a changed callback while initialized:

1. `80102FC8` reads old 16-bit I_MASK, `80102FCC` writes **zero to the entire I_MASK**; delay slot `80102FD4` retains old mask in s3.
2. Non-null branch writes callback at `80102FE0`, ORs its bit into s3 and registered software mask, writes software mask at `80102FF4`. Null branch writes slot zero at `80103004`, clears its bit from s3 and software mask, writes software mask at `80103014`.
3. For index6, `80103074` calls `8010F72C` with a0=2 and a1=(new callback==0). That stub transfers to BIOS C0 selector0A (`8010F72C..734`). No return-value check is present.
4. `80103088` writes s3 back to I_MASK. Thus final foreign bits are preserved **if nothing else mutates mask during this interval**, but foreign IRQs are temporarily masked. The function does not itself execute a CPU interrupt-exclusion syscall. It also does not write I_STAT or timer COUNT/MODE/TARGET.

This contradicts a literal contract of 'never write the whole mask / only ever write bit6'. The valid narrower description is temporary native-global masking, then restore the captured mask with only bit6 changed. Native registrar equivalence does not prove race safety against nested or concurrent mask writers. Do not replace this sequence with invented bit-only hardware writes.

## Dispatcher `80102D98`

`80102E00` marks in-dispatch. Pending work is `I_STAT & I_MASK & software_mask` at `80102DF8..E18`; eleven slots are processed in ascending index order. At `80102E48` a variable shift forms `1<<index`; `80102E54` complements it and `80102E58` writes its low16 bits to I_STAT **before** loading/calling that slot at `80102E5C..E70`. This is clear-before-callback ordering; under normal I_STAT zero-clears-bit semantics, other pending bits are preserved.

The callback is an ordinary `jalr` function with a normal return to `80102E74`; it must not itself perform exception-return. The loop uses s0..s4, so callback must preserve callee-saved registers and stack. The dispatcher frame saves ra/s0..s4 (40 bytes), but preservation of interrupted caller-saved GPR/HI/LO belongs to the outside exception/BIOS boundary and is **not established by this routine alone**. A diagnostic leaf preserving every GPR it changes and leaving HI/LO untouched avoids introducing dependence on undocumented callback argument values.

`80102E88..EB4` rereads pending state and loops again. A continuously retriggering IRQ can therefore prevent exit even if each callback is bounded. A maximum callback instruction count alone is insufficient: trial acceptance must include no permanent pending/retrigger storm. After registered work drains, the fallback checks hardware pending; on its repeated threshold it can clear all I_STAT (`80102F30`). A heartbeat success must not rely on that fallback.

`80102F44` clears in-dispatch and calls `8010F65C`, which transfers to BIOS B0 selector17. Its exception-return/context semantics require an external contract. Callback must return normally to native dispatcher rather than call this selector directly.

## Bounded instruction check executed

Using existing self-authored `Machine` instruction model, executed the authenticated registrar instruction range `80102F68..801030AC` for all2048 11-bit masks × register/unregister transitions: **4096 cases PASS**. Checked callback6, software mask, exact I_MASK zero/final writes, unchanged final foreign bits, old-callback return, expected BIOS call `(2,0)` / `(2,1)`, and no load hazards. Maximum59 native registrar instructions. BIOS C0/0A was stubbed to ordinary return: its effects, concurrency and real interrupt timing were **not tested**. Test ran transiently; no machine data or original code bytes are included here.

## Finite remaining gates for isolated heartbeat trial

1. Confirm selected BIOS C0/0A selector contract for root-counter2 auto-clear and interaction with manual dispatcher I_STAT ack. This is one specific call, not a search for all overlays.
2. Define lifecycle CPU exclusion or prove call placement is non-nested and no mask writer can intervene during registrar update. Current model's atomic acquire is not such proof.
3. Configure heartbeat callback with no SPU/global Flush/MODE read, no extra I_STAT ack, preserving changed GPR/stack, and require positive tick count **and dispatcher exit / title-demo transition**, not just a counter that increments.
4. Stop timer generation before unregister; verify no late callback and pending behavior through the known native dispatch. Do not infer unregister stops the timer: registrar does not touch timer registers.

The finite cold-boot/title/first-demo/title/full-shutdown boundary remains a reasonable experimental scope. This analysis closes registrar/table/ack ordering; it does not certify timer2 as globally unused or authorize the experimental IRQ activation.

## Follow-up: bounded wrapper and published BIOS contract

`80102B5C..80102B88` contains only interface lookup, a24-byte stack frame, saved ra and indirect call through interface+8. It does not disable CPU interrupts. Registrar and dispatcher ranges above have no SR-write or interrupt-enable syscall. This does not prove arbitrary called handlers never reenable interrupts.

Primary reverse-engineering reference checked2026-10-28: [psx-spx Kernel BIOS](https://psx-spx.consoledev.net/kernelbios/#c0ah-changeclearrcnttflag-root-counter-aka-timer). C0/0A changes the timer/vblank handler's auto-ack/early-exception-return policy: flag0 disables that policy, flag1 enables it, and the previous value is returned. Thus native IRQ6 registration selects manual dispatch; unregister selects automatic handling rather than restoring a saved flag. B0/17 restores exception context including HI/LO, except K0. SYS1 clears interrupt-related SR bits and reports whether both had been enabled; SYS2 enables them. Therefore unconditional SYS2 is not an exact arbitrary-state restore. The BIOS does not support nested exceptions.

These published semantics resolve selector identity, not the selected binary's implementation. For the bounded mainline experiment, gate acquisition on the expected enabled SR state before using the conventional SYS1/SYS2 pair; do not use that pair from an interrupt callback or claim arbitrary SR preservation. No critical-section code has been installed here.

Existing accepted `driver/srwf_psf_critical.S` already checks `(SR & 0x401)==0x401` before tail-calling native SYS1 stub and otherwise returns0 without a syscall. Reuse this reviewed wrapper rather than introduce another critical-section mechanism. For this new **mainline acquisition**, require the positive acquired result before mutation; a zero return must reject, not be interpreted as proof that this caller owns an existing critical section. Parent reports existing leave logic calls SYS2 only for result1; this note directly inspected the enter assembly only.

## Selected BIOS binary verification (supersedes missing-selector implementation gate)

Existing user-provided `scph7000.bin`,524288 bytes, SHA256 `e900504d1755f021f861b82c8258c5e6658c7b592f800cccd91f5d32ea380d28`, inspected locally only. No BIOS bytes copied to this document or exported. Below uses the kernel's relocated RAM addresses (corresponding file offset=RAM+FB00); table/target consistency was checked statically, not a current live-RAM snapshot.

- C0 dispatch at kernel600 points to table674; ROM offset10174 holds that table and entry0A at1019C is15D8. Corresponding ROM110D8..110F4: construct8600+a0*4, read old word, store a1, return old word. For timer2 only8608 changes. No MMIO write, no pending clear, no mask change occurs inside this selector.
- Timer2's kernel handler1990..19C4 reads8608; nonzero writes complement40 to I_STAT via pointer6D40 and callsF40; zero returns without that ack/exception return. Test handler1858..18B8 tests hardware mask/status40 and delivers timer event F2000002. Initial setup1508..15D4 initializes timer flag words to1. Thus native registrar selecting0 is exactly compatible with its own later manual clear-before-callback dispatcher; selecting1 on unregister reverts to BIOS auto behavior, not an arbitrary previous flag.
- Syscall dispatch table6C60 entries0..3 are1AD8/1A60/1A98/1AAC. SYS1 at1A60..1A94 computes whether saved TCB SR bits404 are both set, stores return1/0 in saved v0, and clears those bits. SYS2 at1A98..1AA8 ORs404 into saved SR. This directly agrees with the existing SR401 guard on normal entry and leave-only-if-acquired rule.
- B table874 entry17 pointsF40. F40..1014 restores LO atF60, HI atF70, SR via MTC0 atF80, GPRs and savedPC; returns through JR savedPC with RFE at1014. K0 holds the return address and is not a preserved general value. The native callback must return to its dispatcher, not invokeF40 itself.

This closes selected-binary selector/critical-return semantics for the isolated diagnostic. It does not establish timer lifetime ownership or cover a different BIOS/kernel replacement.

## Selected emulator target and mode (static implementation, not measured cadence)

[DuckStation timers.cpp at dd4a0eb77](https://github.com/stenzek/duckstation/blob/dd4a0eb77/src/core/timers.cpp), GitHub content blob `15206dbdac591f0c4113cfab423d25cd56c2194f`, checked2026-10-28. Timer2 /8 is represented as external-clock mode: reset uses counter modulo target without the system-clock reset delay. Consequently target8448 (`0x2100`) yields33868800/(8*8448)=44100/88 Hz in this implementation, not target+1 or target+2. MODE`0x258` sets bits3/4/6/9: target reset, target IRQ, repeat, divide8; pulse and synchronization-disabled follow from cleared bits7/0. Mode writes reset count/IRQ state; no MODE read is needed.

[PSX-SPX timers](https://psx-spx.consoledev.net/timers/) describes target-reset hold cycles for hardware. Therefore the above cadence is scoped to the selected DuckStation source path and must not be advertised as physical-hardware timing proof. Runtime heartbeat rate still needs measurement. The library's old target calculation must not silently replace this explicitly checked division path.

Revision limit: `dd4a0eb77` has **not** been matched to the installed `0.1-12442` executable revision in this pass. 'Selected source' above means the explicitly fetched official revision, not verified installed-binary equivalence. Measure cadence against an independent baseline duration before adopting the constants for playback. In that source, pulse/repeat mode generates a fresh IRQ line edge on every eligible target crossing (line false then true), sets irq_done and leaves request_n true; repeat permits subsequent crossings despite irq_done. Callback therefore does not need to rearm timer MODE or read bit10 on every tick. This behavior too requires installed-build confirmation through the heartbeat gate.
