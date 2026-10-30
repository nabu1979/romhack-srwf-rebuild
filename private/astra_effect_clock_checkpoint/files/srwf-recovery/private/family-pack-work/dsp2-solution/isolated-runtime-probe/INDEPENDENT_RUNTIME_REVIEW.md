# Independent checked-matrix runtime seam review

2026-10-30 01:52 UTC. **CODE-LEVEL GO for these isolated runtime implementation
bytes.** This is not certificate attachment, closed-stream admission, final
resident/media link, physical timing, native SE allocation, audio, or production
acceptance. Default canonical51/14 and record10 refusal remain unchanged.

Exact reviewed sources:

|File|SHA256|
|---|---|
|layer_profile_v2.c|02a4f376582fb29c9fdcbf8cd18e5960e594a65c02d06fc89ed42b3fc4981275|
|layer_profile_v2.h|9a9777250c531f3e9fa360a8c56807b83a404849fd74836412ec61a1eafded79|
|lfo_player.c|34099efcd5564b13d112bfc0fad191724439cc0cc49e4f2863bb827a4b28e17e|
|lfo_player.h|25ce6a31b53df78b94d7bc43308059e54d73f7310410c61ffca5aadffa08d61b|
|test_player_effect.c|f4dcd276afe9cabee62bef851dca637c78f9f3d2920d954b55f55d4685c42516|
|test_effect.c|f5f9cb48e1ca8afdf326a92f3c1d3960b3af3815db05078909ad2396ffc61dc1|

## Finding fixed during review

The initial effect binder scanned sidecar rows before the legacy binder rejected
an impossible or mismatched region count. This could read out of bounds instead
of failing cleanly. Final code checks nonnull state/profile, count1..65536,
profile-region equality, sidecar header/count and entry pointer before the scan.
Independent ASan/UBSan execution includes unreadable row pointer with impossible,
mismatched and zero counts, plus null state, and proves rejection without
adapter/bridge mutation. No remaining concrete defect found in this seam.

## Control and ownership reasoning

For an effect-bound player, the control callback first copies state, applies the
control to that copy, and validates every affected active effect row across both
live notes and retained tails. Only then does it commit the source control and
allow normal refresh. A first valid live row followed by an invalid tail row
therefore returns before control/shadow/record/dirty writes; a permitted CC7
still refreshes live and tail values. This is prospective effect-domain
validation, not a general native rollback mechanism.

Using amp0 for these pure checks is sufficient for effect headroom: increasing
attenuation decreases the mantissa/exponent ratio even across63→64 boundaries;
nearest-integer rounding of nonnegative gains and subsequent master scaling
preserve monotonicity. Independent numerical checks cover522240 TL/ALFO cases
across coefficient extremes/boundaries, with no increase above amp0. Pan,
minimumTL, policy/profile/event identity and coefficient checks are independent
of ALFO phase. Actual pitch/current-owner validation stays on existing paths;
their failure/cancellation is not promised to roll back arbitrary prior writes.

The sidecar remains caller-owned and immutable for its documented lifetime, with
no concurrent/reentrant callers. A legacy rebind clears the pointer via the
existing whole-object initialization; stale generations reject. Cancel still
uses original ownership-token guards. An independent active-effect fixture
combines a foreign-reallocated live slot, an owned live slot and an owned tail:
cancel preserves foreign shadow/record/dirty/KON/KOF byte-for-byte and retires
the owned claims without unsafe rebinding.

## Independently executed evidence

- Final focused player suite under ASan/UBSan; invalid count/header/row
  admission, prospective live+tail rejection, valid control, cancel/rebind/stale
  generation and inherited24-slot/clock/native-ownership regressions pass.
- All5 locked common-player golden scenarios match exactly.
- Actual calculator:32640 attenuation/master null/inactive legacy-equivalence
  pairs plus97920 cases for three certified coefficient shapes against a
  test-only uint64 rational oracle pass. Runtime arithmetic stays uint32.
- Final two candidate sources compile using the pinned Zig hash and production
  MIPS-I/no-delay-filler flags. Opcode scans pass1205+1216 executable words;
  layer object has no imports, player imports only expected existing functions,
  and neither introduces a64-bit multiplication/division helper. This is an
  object check, not a final resident link or cycle/WCET proof.
- Independent all65 null-policy differential completes in228.231s:65 starts and
  closes,269186 native onsets,3911010 source steps and468322 callbacks. Both
  complete66-line outputs are byte-identical to saved run-02-nominal baselines:
  legacy `a183e9ccc5e4ea2005b2fee217942d2aa18656b872bdbd11818561f8bc64b286`;
  callback `10e385a0fc6ecaf76b3a6d9d68f539cb70a31aecc9c8c6b02219615eba4fdcb9`.
  Source-lock, descriptor and canonical-candidate identities reverify unchanged.
  Evidence is `independent-review-all65/verification.json`. This does not select
  or validate the new effect policy and does not confer historical whole-cache
  equality or audio acceptance.

ASan/UBSan use the existing environment's detect_leaks=0 ptrace workaround;
LeakSanitizer is not claimed. Focused binaries/reports reside in temporary
review directories; no original assets, media, frozen sources or external
destinations were modified. The separate certificate and closed-score-order
conditions in ../INDEPENDENT_REVIEW.md remain mandatory before attachment.
