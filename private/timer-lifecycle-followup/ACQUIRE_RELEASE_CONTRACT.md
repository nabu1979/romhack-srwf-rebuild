# F timer2 candidate: fail-closed lifecycle contract

2026-10-28 UTC. Design constraints, not installed IRQ implementation. Authenticated original EXE SHA256 8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d. Refer to GUI_OBSERVATIONS.md for dynamically observed boot; FINDINGS.md for static indirect lifecycle.

## Established

Boot sound path800FA7E8 has v0=1,v1=5 and takes VBlank branch. Timer1 direct initializer80103208 has v0=100,v1=1F801114. Generic IRQ registrar indices are not counter numbers; observed0/3/2 registrations do not establish counter2 availability.

IRQ6 callback=null alone does not establish free counter2: polling/mask-off owner, pending event, or other configuration path remains possible. Registrar80102F68 modifies mask, registered IRQ software bits and BIOS counter-clear setup. Native config8010F73C writes MODE/TARGET without a configuration shadow. Native sound stop800F7698 does not restore timer2 MODE/TARGET.

## Candidate contract (not proven / not enabled)

- Acquire only in a positively known stopped/reinitialized lifecycle with complete known configuration provenance. Unknown provenance fails without writes and keeps existing playback.
- Recheck owner generation, callback and mask bit6 atomically before acquisition; conflict rejects without changing hardware.
- Never read MODE to acquire a snapshot. Write-tracked shadow or specification-proven initial state is required. Even shadow does not preserve arbitrary COUNT phase/pending/internal timer state.
- Thus reject arbitrary borrow-and-restore. Restrict to known initialization boundaries and explicit native priority.
- Invalidate ownership before native alternate sound enters800FA80C from800FA7E8; before sound stop800F7698; before whole reset8006A234; before shutdown800674B8 (at latest before80067540..64maskchanges).
- External IRQ6 registration or counter2 config/reset invalidates self ownership. Never restore an old snapshot after native state changed. Do not restore stale whole I_MASK, only owned bit with a proven contract.
- Ordered stop requires no new ticks, completion of active commit, return of own SPU voices, then callback release. Pending IRQ and BIOS clear-state contracts remain unresolved.

## Next code-only model scope

Model owner-generation invalidation, unknown-provenance rejection, native reset/start/stop priority, and stale-restore rejection independently of hardware. Tests must assert no writes on failed acquire and no changes to foreign IRQ/mask/SPU state. Passing these models will not certify timer availability or authorize IRQ connection.

## Remaining runtime proof

Overlay/indirect config coverage, concrete initial state, all lifecycle acquisition interval ownership, acknowledgement/mask order, stack/GPR preservation and bounded execution budget. Current observations do not close these. No new IRQ, MMIO reads, RAM export or game-media changes were performed.
