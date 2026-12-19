# Independent DSP2 design review

2026-10-30 01:43 UTC. **GO for isolated checked candidate implementation and
tests, with the conditions below. NO GO for live/media/production acceptance.**
The existing canonical 51/14 policy and record10 refusal remain unchanged.
No GUI, game media, canonical cache, frozen closure, or external destination was
modified by this review. Review findings were sent to root and implementation
owner as soon as established.

## Independently checked

- The first-pass manifest's authored/evidence hashes matched at review time.
- Pinned SCSP source and decoded steps26..53 support a memoryless shared
  MIXS2→EFREG2 chain: stage TEMP inputs are overwritten earlier in the same
  sample; no RAM delay, crossfeed, or oscillator enters this path. This is not
  a generic EON substitution and not arbitrary-DSP emulation.
- Re-executed exact transfer check: 927423 pinned-core samples, zero model
  error; exhaustively derived unsaturated signed20 input interval [-723,723].
  This is separate from register replay's incomplete PCM match (82.22%); its
  observed peak384 is not the unsaturation proof.
- Fresh GCC C99 build with -Wall/-Wextra/-Werror; 298355 matrix arithmetic
  cases pass, highest admitted volume3647/16383. Coefficients multiply the gain
  mantissa before exponent division, with bounded uint32 intermediates, then
  independent master components. Errors preserve output instead of clamping.
- Re-executed release lemma: 532480 phase/age cases pass. The conservative
  signed16 input bound recomputes to672 nominal and at ±4410samples under the
  ordering condition below; first/steady maxima672/544 leave margin51.
- Actual maximum gate+release+2*4410 support is190907.672samples, less than
  the3141051.782sample loop. The script's existing tail-only assertion should
  be strengthened to this complete support check for periodic continuation.

Temporary independent numerical reports were written only under /tmp, not over
the original first-pass reports. These are mathematical/host results, not
physical-clock, target mixing-headroom, native allocation, audio, or acceptance
evidence.

## Required contract clarification

The672 claim with independently widened onset/KOFF endpoints requires TOTAL
serialized score note/controller event order, not merely controller events
ordered amongst themselves. `gains_at` uses the note's nominal CC7/CC11 state and
later controls. If an early note is allowed to cross its preceding volume
decrease, that state need not bound its gain. Such reordering is outside this
certificate; do not present it as covered by ±100ms. Certify the immutable
serialized source/target streams and reject external injection/rewrites instead
of silently widening the claimed domain. Physical endpoint error is still an
explicit condition to connect to existing clock evidence, not newly proved here.

The loop fixed-point check stores CC7, CC11, and combined amplitude state, not
all driver program/pan/bend state. That is sufficient for this amplitude proof
only alongside pinned routing/score/programs, used-key scale0 under every legal
bend, and nonnegative ALFO attenuation; describe it precisely.

## Implementation conditions and small tests

1. Recompute a fail-closed semantic/bound certificate from the fixed F source
   inputs. Bind DSP program/coefficients, mixer/return2, tone, sequence and driver
   identities; BGM-only bus2, sequence volume≤128, complete event order and
   bounded endpoints are conditions. Do not trust JSON pass flags, a selected
   onset, or a record-number exception. Tampered or unknown inputs still refuse.
2. Keep an immutable per-profile sidecar with profile/schema/certificate
   identity and lifetime/rebind/reset rules. Fixed matrix rows are valid only
   with the certified effective direct pan. Return pan is independent; never
   repan wet with direct CC10. Preserve the single existing EG/LFO and owned
   voice write path; no extra voices, ADPCM, or SPU work RAM.
3. Null/disabled policy must remain legacy-equivalent. Check source TL/control,
   pan, coefficient and headroom domains before output writes. Test symmetric,
   asymmetric, zero and endpoint masters; Q16 rounding, negative source floors,
   ±723/724 boundary; bad policy/profile/certificate and output preservation.
   MinTL alone is NOT an aggregate overlap/order certificate.
4. Pure evaluator output preservation is not whole-control rollback. Current
   `sln_control` mutates channel state before `refresh_channel`, which calculates
   and applies live voices sequentially, then tails. New policy must prevalidate
   prospective controls/all affected rows, or terminally cancel using existing
   owned cleanup on any policy/domain failure. Prove behavior when an earlier
   valid row was applied before a later invalid row, including retained tails,
   stolen/foreign ownership, late refresh and no unsafe rebind. Never claim
   atomic rollback without implementing it.
5. Run unchanged-profile/common regression, host sanitizers, native ownership
   tests, MIPS-I opcode/link checks and no new64-bit arithmetic helper. Preserve
   existing51 outputs and explicit bus4 diagnostics; all sample/score/keyfit/
   controller/allocation data stay unchanged. Independently review the actual
   certificate/runtime diff before native audio or media, then use existing
   standard-DuckStation stop/restart/SE/voice gates and eventual single F
   SoundTest acceptance, not another user demo.

The isolated nullable calculator prototype is an appropriate arithmetic seam,
not an admission mechanism. Its fixed-pan/minTL checks do not by themselves
satisfy the certificate and live-control gates above. Remaining source integer
slot/DSP floor quantization, one-sample wet delay, interpolation/EG/LFO and mixed
output clipping differences remain explicit. No full SCSP equivalence or
perceptual acceptance is claimed.
