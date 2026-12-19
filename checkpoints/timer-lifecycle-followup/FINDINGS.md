# Local follow-on only; outside pending save manifest

2026-10-28 UTC. Main EXE SHA remains 8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d. Read-only static work, no live timer reads or IRQ/media changes.

## Narrowed lifecycle

1. Original sound start call `80053FE4` invokes `800FA8B8`; that wrapper calls `800FA668` with a0=0 at `800FA8C0/4`. This is the known VBlank path after internal mode5 setup. There is also a distinct wrapper `800FA898` supplying a0=1. No direct JAL or literal pointer to that wrapper occurs in this main image, but computed/overlay callers are not excluded.
2. In `800FA668`, internal mode5 does not alone determine dispatch: a0=0 sets VBlank flag at `8012D54C`, a0!=0 takes identifier `F2000003` and target1 then the alternate configuration/IRQarg0 path. The helper rejects counter3, so this is not evidence of timer3 hardware.
3. Native sound stop `800F7698`, directly called at `8005420C`, consults the same state. VBlank branch removes callback through `80102BBC(0)` at `800F76E4`; alternate branch restores IRQarg0 previous callback or unregisters IRQarg6 through `80102B5C`. The stop does not itself establish that timer2 is disabled afterward.
4. Game shutdown-like routine `800674B8` disables mask bits0..3 after audio/other teardown calls, then invokes native reset helpers. Its sole direct caller `80067404` lies after a loop controlled by byte `801453C4`; lifecycle name remains inferred, not verified.
5. Reset-all routine `8006A234` appears at table address `80128010`, index1 in table based `8012800C`. Dispatcher `8006A1D0` obtains a byte from pointer `[80145410]`, indexes that table, then JALR at `8006A1FC`. Reset routine stops subsystems, resets counts0..3, then calls sound initialization `80053EA8` again at `8006A2B8`. Thus timer state is demonstrably reinitialized by an indirect command/state dispatch, not only initial boot.

## Overlay coverage

ISO inventory contains 27 root files. First-sector PS-X EXE signature check finds only original SLPS_017.27 and added SRWFMOD.EXE. FCORE.BIN is the added resident binary; archive/data files do not have PS-X EXE headers. This is **not** proof that archives contain no raw/packed executable overlays. No archive decompression or execution classification is claimed. `disc-index.json` and `header-results.json` contain metadata/hashes only.

## Decision and minimal additional observation

No timer can yet be certified available for 501Hz. The useful next observation is not a timer-register snapshot and not another busy-tail trace. If/when a diagnostic is separately reviewed, count native entry into configuration `8010F73C`, reset `8010F874`, mask enable/disable `8010F810/840`, and registrar `80102F68`, with only index/argument and caller classification. Include the indirect reset command `8006A234` and sound start/stop. Cover the already available title-to-demo battle and return transition, then a normal map/menu transition only if required evidence remains absent. Mode registers must not be read for this purpose. Existing GUI breakpoints at these entry points could provide an initial non-patching observation if practical.

Absence during one demo is only bounded evidence. Actual timer choice still requires overlay ownership coverage or a carefully specified acquire/restore lifecycle. Keep owned-only commit semantics independent; no safe high-frequency connection has been established here.
