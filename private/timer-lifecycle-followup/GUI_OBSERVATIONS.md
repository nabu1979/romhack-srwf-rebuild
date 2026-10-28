# Native timer lifecycle GUI observations — 2026-10-28 UTC

Same reconstructed trace CUE previously authenticated (raw SHA708e7661c8ce7bfea88ed0dc79965812dfa669b53de0783fcdd1f7e68ce9c616), v007 sound baseline. No new image, RAM export, old state, memory/register writes, timer MODE/MMIO reads.

Execute-only GUI breakpoints:8010F73C configuration,8010F874 reset,80102F68 registrar. Initial approximately2min resumed battle-demo / Return,L input window yielded no observed hits. Scene transition not captured, so this is not proof of absence during a specific transition.

Then standard System > Restart Game on same media; resume. Initial boot observation (not in-game sound reinitialization):
-22:32 UTC PC80102F68, status Hit Execute breakpoint2 at80102F68 HitCount1. a0=0,a1=80103244,a2=1,a3=2A,ra=80102B7C.
-Callstack80102B74→80103224→80102D54→80102B44→800671B4→80053184.
-Do not infer parameter meanings without static-code corroboration. Breakpoint table count columns appeared stale/misaligned after rebuild; exact PC/status and registers are the observation source.

## Resume observation 22:39 UTC
- Files and GUI remained after agent/environment reconnection; no full restoration required.
- Native screenshot PC 80102F68, status registrar breakpoint2 HitCount3. a0=2, a1=80105574, a2=1, a3=2A. Callstack 80102B74→8010509C→801036A4→8010361C→80057158→8006720C→80053184. Parameter interpretation pending static corroboration.
- Clicked continue at22:39:19; immediate screenshot remained same PC/status. Subsequent get_window_state failed `exec-server transport disconnected`. Continuation outcome uncertain; inspect state before any retry.
-22:40 UTC CUA recovered without restart. AX Pause/Continue unchecked and step controls disabled proved running; old PC/status retained last-stop snapshot. Manual pause at22:40:51 gave PC80102ACC (not a breakpoint). Thus continue had succeeded.
-22:41:26 standard F10 image copied through Thunar to `/workspace/shared/SRWF_trace 2026-10-29-07-41-26.png`: Getter/Ryo battle-demo attack with HP2560/3500 vs4000/4000. This anchors the no-further-hit interval to demo battle, not arbitrary idle.
-Static corroboration (read-only child): registrar a0 is IRQ table index, callback[8012DAE0+a0*4], I_MASK pointer8012EB6C→1F801074. a0=2/a1=80105574 is CD-ROM IRQ, callback and80103EEC reference1F801800/803. IRQ4/5/6 correspond counter0/1/2. a0=0 is existing dispatcher, not timer0. No semantic claims for a2/a3.
-22:43 debugger reopened; breakpoint list rebuilt IDs/counts, now0:80102F68,1:8010F874,2:8010F73C, all count0. Counts cannot be compared across debugger reopen. Old stopped PC80102ACC remained displayed. No timer availability conclusion.

## Focused standard-boot pass 22:48 UTC
Read-only static corroboration found timer1 MODE direct store at80103208 (initialpointer8012EBA8→1F801114, value0x100), bypassing confighelper. Sound normal path80053FE4→800FA8B8→800FA668(a0=0), whose VBlank branch can bypass timer2config/reset. Added execute-only BP80103208 and800FA7E8 to existing3, same media standardrestart confirmed BIOS PC BFC00000, then resumed22:48UTC. Observe only GPR/caller; no timer MMIO reads.
-22:49:00 BP80103208 Hit1: v0=00000100,v1=1F801114; instruction sw v0,0(v1); ra80102D5C, chain80102D54→80102B44→800671B4→80053184. This confirms direct timer1 initialization on this boot, not its MODE read.
-Next registrar Hit1 a0=0,a1=80103244 chain80102B74→80103224→80102D54→80102B44→800671B4→80053184.
-Next registrar Hit2 a0=3,a1=80103358 chain80102B74→80103338→80102D64→80102B44→800671B4→80053184. IRQ ID3, not counter3. Continued once22:50.
-22:50 registrar Hit3 repeats CD-ROM a0=2,a1=80105574 and same previously recorded chain; continued once.
-22:51 BP800FA7E8 Hit1: v0=1,v1=5,s1=44E8,s2=F2000002,ra800FA8C8, chain800FA8C0→80053FE4→80067224→80053184. Exact instruction BEQ v0,zero,800FA80C; sincev0=1, falls through to VBlank path (800FA7FC callback registrar), bypassing800FA814reset/800FA824config. Native screenshot confirms branch and helper addresses. This confirms this boot selects VBlank sound, not a timer2 ownership guarantee outside this path. Currently paused before branch, no newIRQ.
