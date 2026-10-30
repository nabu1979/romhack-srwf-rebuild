# Stop failure02: released-certificate lifetime investigation

2026-10-30 UTC. Frozen media01/02, source and builds unchanged. No GUI, install, savestate, ROM/disassembly export or repository mutation. All authored tests/reports are in this new stop-failure-02 subtree.

## Confirmed original Stop semantics

Original MAIN Stop-handler0x80054D24 dispatches playing state0x81 to fade setup0x80054E14 and changes state to0x83. A repeated Stop while0x83 is a no-op branch0x80054ECC, not inherently a second hard Stop. Paused state0x84 invokes hard-Stop branch0x80054DA8 (volume0→native Stop→SeqClose→VabClose). Fade timing depends actual command decrement/factor; no actual GUI command bytes were observed here. Native0x800F756C negates its a1 argument into a ramp delta, so a controlled zero argument is not evidence of a real ramp toward0.

24 independently executed original MAIN cases show the fade request and separate paused hard-Stop path leave an already post-owned-Stop54-byte native record unchanged. Native volume updates shadow values, and native Stop repeats state/pitch/on-indicator0 already captured. This does not reproduce the actual GUI callback sequence, but it excludes those known original record writes as sufficient causes of a certificate mismatch.

## Strong candidate mechanism, not yet actual-GUI attribution

The corrected RRA bank observer still treats any loss of `released_same_bank` as FAILED/error on every service. An observed native foreign assignment to the same physical released voice changes its SVL epoch and owner/VAB/record identity. For a DIFFERENT VAB this need not set held-bank unknown_force: global foreign history poisons the foreign VAB only. Thus the resulting signature can be failed1/errors accumulating/unknown0, consistent with the reported Stop interaction. The prior continuous same-bank custom note path explicitly supersedes the hazard at authenticated commit, so it does not have the same failure mode.

The first independently run original SE-call scenario selected a different unused physical voice4 rather than pending released voice3; it stayed healthy. That is NOT a reproduced counterexample. An additional authenticated-native capacity scenario is running to force the allocator to reuse a released physical voice using normal native assignments, without synthetic epoch writes. It can establish this code path, not actual menu occupancy.

Actual-run discrimination needs only bounded own diagnostics for one failing slot: old released epoch/current slot epoch, current owner/VAB/state and differing captured record offsets, plus phase/tracked/force_pending/koff_consumed. No broad RAM export is needed.

## Safe remedy boundary

Do not normalize arbitrary changed owner/VAB/epoch into an old `srt_token`; it must retain no native-write authority after reassignment. Separate loss of tail-write ownership from physical bank lifetime: retain the old-bank dirty hazard without a fatal score error, and resolve it only through a separate authenticated read-only handoff/quiescence certificate (latest physical epoch, exact later KOFF after KON, warmup, no triggers, synchronized ENVX0 and stable qualified bank/run), or an authenticated same-bank custom assignment already supported. Unknown or same-bank foreign ownership retains the stricter existing hold. Merely accepting new metadata or ENVX0 alone is unsafe.
