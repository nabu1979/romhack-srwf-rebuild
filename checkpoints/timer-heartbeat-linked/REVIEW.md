# Independent linked callback review

2026-10-28 UTC. No GUI, IRQ activation or media modification performed.

## Fixed during review

Initial code wrote MODE/TARGET/COUNT before native registration validation. A failed registration therefore left a changed timer even though callback acquisition failed. Parent moved registration and postcondition readback ahead of timer writes, and added configured state+28 to guard teardown. Reproduced register failure with incoming target1234/count99; updated implementation preserves these and originalMODE0x200. This is not a claim to restore arbitrary already-configured hardware after a successful lease.

## Additional checks

`review_test.py` supplements `test_link.py`; it uses its authenticated-hook inputs and instruction machine. Native and BIOS APIs remain explicit stubs.

- Eight seeds with legal caller-saved GPR and HI/LO clobbers in native critical/registrar stubs: native-first wrapper returns the native outputs exactly, including GPR/HI/LO/SP.
- Terminal stop followed by late heartbeat does not increment the counter.
- All1024 combinations of foreign11-bit IRQ pending/mask values excluding bit6: modeled I_STAT write-zero-clear and native registrar final masks preserve every foreign bit through successful arm and stop; injected pendingbit6 is cleared by stop.
- Failed registrar leaves non-default timer target/count unchanged.

Review found no additional concrete code defect after the registration ordering correction. The original guard fixture should seed configured+28=1 and active MODE258 so each targeted guard checks timer-disable writes as well as callback removal; parent was notified. The added review's arm->stop cases already cover configured state.

## Limits

No real IRQ or native timing was executed. Stubs do not prove native API implementation or arbitrary concurrent writer safety; selected BIOS/static native evidence is separate. The trial remains one-shot, isolated, and terminal after a lifecycle guard. Linked loader validation, postimage verification and bounded runtime route must still be completed before reporting experimental success.
