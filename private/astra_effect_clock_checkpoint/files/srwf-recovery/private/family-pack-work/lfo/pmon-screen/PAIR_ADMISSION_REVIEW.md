# Adjacent PMON pair: admission/ownership screen, not adoption

Existing contracts do **not** admit a carrier+modulator as one source note,
guarantee adjacent native allocations, or revoke a hardware PMON relationship
when either member is reused. `test_pair_admission.c` passed 576 geometry
combinations / 23 ordered adjacent pairs / 92 existing-guard cases under
ASan+UBSan. These tests demonstrate current limitations, not a working pair API.
Actual compiled source hashes are retained in `host-test-report.json`; source
anchors below were supplied by a read-only reviewer at revision a70516b3.
Do not assume that revision and current local sources are identical solely from
the anchors; the hash-bound local execution is the actual test evidence.

## Code anchors and architectural cost

- `srwf-code-recovery/driver/srwf_voice_lease.h:21–28` and `.c:11–45`:
  observe/capture successful single-voice allocations and validate epochs.
  Batch count2 does not allocate, reserve, KeyOn, select adjacency or roll back.
- `driver/srwf_voice_shadow.c:15–27`: a note ID cannot be claimed on two voices;
  ownership examines one native tuple.
- `private/astra-common-converter/runtime_lfo_native/srwf_native_voice.c:11,71–100`:
  allocator observer only advances one epoch; calculated note-on is single-voice,
  nonrecursive and monotonic-note-ID. Multi-bit returns fault after native
  allocation; a hidden helper cannot simply reuse or consume source note IDs.
- `driver/srwf_native_alloc_exit.S`: success observation at800FF4C0 occurs before
  caller owner/state writes, but currently has no PMON cleanup. Native allocator
  priority/age/steal semantics do not offer requested adjacent-index allocation.
- `private/reconstruction-v5/src/srwf_layer_native.c:6–15,77–113,143–149`:
  deferred reap and per-voice tail capture/refresh cannot synchronously prevent
  hardware modulation of a replacement voice.
- `driver/srwf_release_tail.c:15–27`: carrier-tail predicate does not include its
  preceding modulator. The host test confirms modulator steal leaves carrier
  live or tail ownership true.
- `private/native-entry-reconstruction/src/common_entry.c:34–35,88–99`:
  original stop/close and sample-bank lifetime remain authoritative.

**Critical difference from pitch-only writes:** stale-token rejection stops
future CPU writes, but a previously enabled PMON bit continues acting every
SPU sample. Either member's handoff requires synchronous owned-bit revocation
before foreign KON/Flush exposes the reused voice. That is a common allocator
hook behavior change, not merely a second ordinary lease.

## Finite tests needed before considering implementation

1. Admission: all576 ordered combinations (only23 are adjacent); first/second
   failure, nonadjacent return, second allocation stealing the first, note-ID
   ordering/wrap and recursive helper request. No retry-until-pair loop and no
   unowned rollback: native allocation can already alter SE/ages.
2. Either-member mutation: steal, release, reset, same-tuple ABA and session
   changes, both orders and all publication boundaries. Synchronous PMON revoke;
   old cleanup must not clear a new pair's or foreign owner's mask.
3. Tail/lifetime: carrier gate-off with helper held; either member stolen during
   audible tail; pre-Flush note-off; tail completion versus logical gate; sample
   bank stop/close. Existing single-voice tail proof is insufficient.
4. Shared PMON/Flush: all carrier bits1..23 and both halfwords, seeded foreign
   bits; authentic Flush/KeyOn/noise/init/stop interaction. Original Flush model
   is available at `private/owned_commit_model/native_flush.py`; this PMON-specific
   composition has NOT been tested in the present screen.
5. Pressure/lifecycle: all24 voices, native SE/voice/noise, pause/resume, song
   transitions, failed start, stop/close/reset and retirement. No reserved/free
   voice assumption or voice-count changes.

No new pair API, driver/allocator/SPU writes, GUI operation or production change
was performed. Hardware cleanup and pair selection materially enlarge common
integration; waveform feasibility alone cannot make PMON lower-intrusion.
