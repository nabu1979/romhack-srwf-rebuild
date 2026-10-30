# Diagnostic-only final probe: terminal tests

Final compact core:
`f3d8a28828ea4be7cc60d3cb4886e8e2ffdd02cfa1ab1f7e6c3f051289a58258`
(235520 bytes). No behavior fix, media/GUI action, source mutation, snapshot or
repository action is performed by these tests.

`probe-final.json` passes:

- Real compact init:19607270 interpreted instructions. No full65 or selected-song
  scan is repeated for this diagnostic-only candidate.
- All24 tracked bits and all24 force-pending bits independently, plus one combined
  flags/counters/state input: **49 aggregate cases**. Inputs intentionally include
  dirty0 with a held flag, so reason bits/masks can expose that inconsistent state.
  These are private diagnostic inputs while RRD is unbound, never ownership/free
  certificates or claims of normal production reachability.
- Publication sequences are even/stable with the format tag after completion;
  odd/even sequence writes occur under native exclusion. All-zero unpublished
  last_blocked is rejected. Latest has post-service phase1; last_blocked is only
  actual pre-MAIN blocked phase0, and persists after a following unblocked frame.
- Actual generic native-bank pending, busy0, stationary COUNT, then ordinary
  quiet/free demonstrate current/latest and retained blocked diagnostics.
- Old09a versus final ABI controls: idle and actual original type5 command at both
  public SP alignments0/4. Return values, ABI registers, IRQ and HI/LO agree. Exact
  before/after RAM deltas agree excluding **only diagnostic globals and caller
  stack**; differently linked core-image baselines are not compared as data.
  Idle non-diagnostic delta is0 bytes; active native command changes the same11
  bytes. MMIO read/write traces are empty in these no-pending ABI cases.

Instruction cost is not a timing/WCET noninterference claim. Existing COUNT reads
in a timed pending case can legitimately return different values due solely to
extra diagnostic instruction time; the ABI controls do not assert otherwise.

`../report.json` separately records the bounded old09a gen2 path. Real second
Play/rebind, source onset, one source-derived eligible gate/Flush/terminal
observation, Stop/Close/VabClose and queued MAIN switch complete without a flag /
dirty invariant violation. The old GUI stall cause remains **unidentified**;
dirty read provenance and all24 old flags were unavailable. KOFF residue alone
is harmless and is not treated as a pending hazard.

Synthetic native RAM/bank/context/SPU/timer and BIOS endpoints remain model
assumptions. No actual GUI, audio, complete ADPCM/ADSR or timing acceptance is
claimed. Caches/objects/binaries/assets/media/state material are excluded from
the source-only inventory.
