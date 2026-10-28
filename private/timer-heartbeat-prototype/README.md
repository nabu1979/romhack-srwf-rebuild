# F-only heartbeat leaf: unlinked prototype

2026-10-28 UTC. Original code only. No IRQ activation, patch application, game-media generation, emulator register read/write, or runtime verification.

The callback increments a saturating diagnostic counter only when enabled is exactly1, expected/current generation match, and inflight is0. It uses no SPU, timer, I_STAT, I_MASK, BIOS call, allocation, or global sound Flush. The native dispatcher owns acknowledgement: authenticated-main analysis locates pre-callback I_STAT acknowledgement at80102E58 and callback JALR at80102E6C.

`python test_heartbeat.py`:192 instruction-model cases;160 bytes, maximum40 executed instructions,16 additional stack bytes. Every GPR and HI/LO preserved, no modeled load-delay hazard, writes restricted to its stack plus owned inflight/tick words. Instruction count is not a measured hardware-cycle bound. Tests use the existing local MIPS machine from tools/test_psf_resident_loader.py and assembler from tools/psf_resident_loader.py in srwf-code-recovery. The model addresses80270000/80271000 are synthetic placeholders, **not allocated resident addresses**.

State layout: +0 enabled, +4 current generation, +8 expected generation, +12 inflight, +16 saturating ticks. The callbacks do not themselves establish exclusive ownership, acknowledge hardware, or change IRQ enable state.

## One-shot diagnostic constraint

For the first isolated F trial, arm only once after the identified native VBlank initialization. Once a lifecycle guard stops it, enabled remains0 until the emulated machine is fully shut down; no in-session rearm. This is essential: a same-address callback and a rewritten expected-generation word cannot distinguish an old pending hardware interrupt after rearm. The generation comparison here blocks invalidated state, **not** arbitrary late-interrupt provenance. No claim of solving that stronger problem is made.

The isolated route is title -> first automatic battle demo -> title, then shutdown and baseline cold boot. A guard firing terminates the route rather than automatically rearming. Captured counter evidence must be a normal permitted debugger observation, not the denied RAM export. No user audition is needed at heartbeat stage; original audio/video transitions remain host-capture checks.

## Exact gates before installation

1. Resolve native wrapper/registrar critical-section and BIOS C0/0A side effects against authenticated original instructions; account for temporary full-I_MASK zeroing, not merely its final owned-bit difference.
2. Allocate disjoint code/state using validated accepted resident/BSS bounds and validate all original hook preimages.
3. Implement arm/disarm/lifecycle guards with one-shot terminal stop and dispatcher callback identity checks. Keep the callback unlinked until these pass.
4. Parent reconciles authorization for a new heartbeat IRQ diagnostic build. This prototype has no installer and does not turn on any IRQ.

A passing callback unit test is neither timer2 availability proof nor production acceptance. All-gameplay and all-song deployment remain separate later gates.
