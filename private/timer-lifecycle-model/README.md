# F-only timer lifecycle contract model

Pure Python state model. No device, emulator, ROM bytes, timer MMIO, media edits, or IRQ activation. Run `python test_lifecycle.py` in this directory. 2026-10-28 UTC: 8 tests passed; rejection test includes six independently enumerated conditions.

The model separates external proof (`known_stopped`, `native_vblank`) from acquisition. These booleans are not evidence. No production path is allowed to assert them merely because callback6 is null or the GUI had no breakpoint hit.

`acquire(observed_generation)` models atomic revalidation; actual implementation still requires a correct interrupt exclusion mechanism. Tokens are generation-specific. Native start/reset/stop invalidates an acquired lease before applying native changes. Release clears only own callback/mask bit and own voices, never restores an arbitrary snapshot. Unknown provenance after release requires fresh proof.

If a commit is active, native_change returns false and blocks new ticks, rather than spin-waiting. A real single-core IRQ implementation must never wait synchronously for an interrupted commit: it must defer native work safely or prove that entry cannot overlap. The model does not establish such scheduling feasibility. It also does not simulate pending IRQ acknowledgement, BIOS registrar state, timer phase, CPU cycles, or SPU timing.

Validation is bounded to lifecycle ordering, no-op rejection, stale token rejection, and foreign-state preservation under this model's API. All hardware writer paths must be mapped separately; unobserved direct writes violate the model's assumptions.
