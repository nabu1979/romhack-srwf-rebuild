# SRWF main-image timer / IRQ census

Checked 2026-10-28 UTC. F only. This is static analysis and synthetic instruction execution, not runtime timer ownership certification or a new IRQ implementation.

## Evidence and reproduction

- Main repository baseline: `365af1d4b5858eb97eb056c84a66566993a0c7e4`.
- Input: local v006 original `SLPS_017.27`, SHA-256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`.
- `census.py` authenticates that input and reports 33 MMIO-access candidates and 21 selected direct-helper-call candidates. It scans the main image only, not overlays.
- `test_counter_helpers.py`: 44 passing executions of authenticated helper instructions in a synthetic MIPS memory model. 32 configuration cases, four reset cases, four mask-enable cases, four mask-disable cases. No load-delay hazards reported by the existing model. This tests interpreted memory writes, not hardware timing or interrupt delivery.
- Test dependency: repository `tools/test_psf_resident_loader.py`; original helper bytes are read locally, never embedded in these deliverables.

From the workspace root:

```sh
python srwf-code-recovery/private/timer_irq_census/census.py srwf-recovery/private/v006/files/SLPS_017.27 --out srwf-code-recovery/private/timer_irq_census/census.json
python srwf-code-recovery/private/timer_irq_census/test_counter_helpers.py
```

## Original instruction interpretations

Addresses below identify code, not an instruction-byte payload.

| Entry | Actual behavior | Principal access sites |
|---|---|---|
| `8010F73C` | Root-counter configuration, rejects `(a0 & FFFF) >= 3`. Writes MODE=0, TARGET=a1, generated MODE. | `8010F768`, `8010F76C`, `8010F7CC` |
| `8010F7D8` | Root-counter COUNT read for index <3. | Read-only helper; not executed against real hardware in this investigation. |
| `8010F810` | Enables I_MASK table bit for supplied index. | `8010F83C` |
| `8010F840` | Disables I_MASK table bit. | `8010F870` |
| `8010F874` | Resets COUNT to zero for index <3; index3 returns zero without write. | `8010F898` |

The configuration helper is **not** a BIOS-event wrapper; the reset helper is not a complete timer setup operation. Initial root-counter base is stored at `80145158`; I_STAT base at `80145154`, with I_MASK at base+4. Bits for indices0..3 at `8014515C..80145168` are `10,20,40,1`. Index3 has special mask behavior but is rejected by count configuration/reset. No extrapolation to other indices is justified.

MODE generation checked against original instructions: starts at `48`; indices0/1 add bit0 when argument bit10 is set and bit100 when argument bit1 is clear; index2 adds bit200 when argument bit1 is clear; argument bit1000 adds bit10.

### Existing resource touches

- Timer1 MODE receives `100` during native initializer at `80103208` through initial pointer `8012EBA8`. Timer1 COUNT is referenced in native wait-related code at `80102940`, `80102950`, `80102A58`, `80102A6C`, through pointer `8012DA70`. This is existing use, not a spare timer.
- Alternative native sound initialization at `800FA814` / `800FA824` resets and configures timer2: argument identifier `F2000002`, target `44E8`, mode argument `1000`. The currently observed VBlank path does not prove this alternate owner can never become active.
- Game routine callsites `80067540..80067564` disable mask bits for identifiers0..3; `8006A274..8006A298` call reset for identifiers0..3 (reset3 is rejected by helper). The caller's whole lifecycle is not proven; do not label this startup or shutdown solely from these calls.
- Timer0 mask-enable call at `80067244` is another known touch. Therefore none of timers0,1,2 is established unused by this census.

### IRQ registration and indirect paths

- `80102B5C` loads runtime table pointer from `8012EB64`, then function at table+8; `80102B74` invokes it indirectly with arguments preserved. Static direct JAL census does not close this runtime pointer's full lifecycle.
- `80102BBC` obtains function at the same table+14, passes caller a0 as a1, forces a0=4 in the call delay slot. This is **sound slot4 within the eight-slot dispatch facility**, not hardware timer IRQ4.
- `801031EC` initializer clears eight callback slots at `8012EB84`, clears dispatch counter `8012EBA4`, and registers dispatcher `80103244` through generic wrapper at `80103224` with argument0.
- Dispatcher `80103244` increments the counter at `80103270`, loops eight callback slots and calls through `80103284`.
- Setter `801032B0` updates selected slot and returns previous pointer; local inspected body does not establish argument bounds enforcement.
- Generic registrar `80102F68` handles callback table at `8012DAE0`, temporarily clears I_MASK at `80102FCC`, updates software state, and restores I_MASK at `80103088`. Selected IRQ IDs involve further wrappers. Their hardware/BIOS lifecycle remains a separate proof obligation.

## What this does and does not justify

**No safe spare timer or IRQ is established.** Existing direct access helpers merely make mechanisms visible; they do not authorize or establish safety of a 501Hz hook. Historical empty callback slots likewise do not prove available lifetime ownership.

The shortest useful next sequence is:

1. Finish independent owned-only SPU commit proof: foreign voice/SE register state unchanged; no repeated KON/ADSR application; bounded queue with explicit overflow semantics.
2. Before any timer hookup, identify chosen timer's owner and lifecycle across native initialization, title/map/battle/transition and teardown, including overlays. If observing configuration is needed, use existing callsite arguments/registration transitions rather than reading timer MODE registers, whose reads can have side effects.
3. Prove interrupt-context register/stack preservation, interrupt acknowledgement/masking order, concurrency with native sound busy handling, and bounded execution budget. No current census closes those obligations.
4. Only then select and review a concrete connection candidate. A synthetic helper pass is not runtime approval or sound-quality evidence.

## Coverage limits

Linear main-image scan mixes code/data and does not build a control-flow graph. Constants reset after branch/call delay slots; no predecessor merging or complete ABI propagation. Initial-image hardware pointers may change. Indirect/computed accesses and loaded overlays may be missed. Synthetic interpreter correctness is inherited, not a cycle-accurate emulator proof. No real timer MMIO read/write, RAM export, IRQ installation, medium modification, or external game-media upload occurred in this subtask.

## Code-only save candidates

`census.py`, `inspect_original.py`, `test_counter_helpers.py`, `census.json`, `helper-tests.json`, this report, and `MANIFEST.json`. No original game byte arrays, media, samples, or runtime RAM data are included. External save approval/scope is for the parent to reconcile; this subtask only creates local files.
