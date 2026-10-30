# Protocol erratum: native ramp flag0x20 is retained

2026-10-30 UTC. **Expected original semantics; no engine/image change.**

The media03 protocol incorrectly required the native ramp flag0x20 to clear at
fade completion. That requirement is withdrawn. The corrected document is
`NORMAL_BOOT_PROTOCOL_CORRECTED.md`; original protocol/source manifests/media
remain byte-identical for historical evidence.

Already-existing evidence directly supports this decision:
- Original native fade audit executes272 original ramp calls, including two
  post-duration calls per case. Its test asserts context flags remain0x20:
  completion clears0x10, not0x20.
- `../stop-failure-02/quiet-fix/tests/ui-original-components.json` records final
  callbacks128–132 state0x81, volumes0/0, flags32, no nativeStop/Close/VabClose.
- `../stop-failure-02/quiet-fix/tests/ui-linked-completion.json` records the same
  on exact71e6 candidate at137callbacks/source1144, with everyfault0.

The actual media03 GUI snapshot state81/volumes0/0/errors0/failed0/unknown0 with
flags0x20 therefore meets the intended fade gate. Continue the already-authorized
ONE same-No16 Play, then ONE NextNo17 native Play. Do not repeat Stop, patch flags,
reset state, add Flushes, or change engine behavior to satisfy the mistaken test.

This was a protocol-writing error despite available test evidence, not a newly
found runtime defect. Actual replay/native-cue lifetime acceptance remains with
the root/GUI owner; no GUI action, new image, source, repo or upload by this worker.
