# F common processing: next deliverable and remaining gates

## Latest explicit user requirement (not a completed result)

Slack `D0CB4KXATJS`, thread `1793149525.689599`, user message
`1793314485.886369`:

> このゲームにはオプションにサウンドテストがあるので、そこで曲を見ひととおり聞ける。すべて入れ替えてサウンドテストできけるようにして。ただし、今予定している曲関係作業の後で良い

After the current music work, deliver **one full-F replacement build**, which is
naturally auditioned through the **existing Options/SoundTest** because it uses
the same game BGM loading/playback hooks. SoundTest is the acceptance/listening
route, **not a separate rendering feature, menu redesign, or extra user task**.
Do not turn this into separate three-song demos or dozens of approval requests.
This does not imply the present technical-cue builds are complete.

User clarification, Slack message `1793315291.361839` (quoted verbatim):

> 今日を置き換える過程でサウンドテストでも同じ方式で聴けるようになると思っていたが、別で手間がかかるものなのかな

The parent acknowledged a wording correction: replacing the BGM already makes
those replacements available through existing SoundTest. The No18 actual-game
validation proves that common path. **Do not invent additional SoundTest
architecture/menu changes or new requirements for the user.**

F only; F Final is outside this step. Use the custom PS SPU driver and standard
DuckStation with previously approved8MiB configuration, no emulator modification
and no XA music streaming. Preserve native SE/voice and ordinary BGM transitions.

## Current finite sequence

1. Reconstructed common driver: all65 host event/state regression, native entry
   ABI/instruction integration, then actual-game record31 Mio on DuckStation.
2. Actual-game record32 diagnostic EON/dry comparison against the surviving
   user-accepted v5 PCM; distinguish newly reconstructed bytes/policy from the
   lost earlier accepted implementation.
3. Target shared feature families rather than endlessly polish individual songs:
   - record7: high-key sample variant;
   - record8: zero-LEA sample handling;
   - record61: pingpong loop conversion;
   - record9: conditional RR0 sample-silent gate proof, declared callback735 and
     relative KON/KOFF displacement1470 sample contract, forced-stop quality;
   - record14: fast source LFO under60Hz value updates; no new500Hz IRQ adopted;
   - record10: live DSP bus2, not resolved by the bus4 diagnostic policy.
4. Integrate the full F BGM replacement into one coherent local build. The user
   auditions the replaced songs through the existing SoundTest, without a
   separate SoundTest implementation. Keep common host coverage and targeted
   actual-game regressions as admission gates.

The family's physical/sample timing assumptions require real emulator/SPU-path
measurements. Host simulation and video60fps are not substitutes. No physical
PlayStation console has been tested: use **実ゲーム / 実録音（DuckStation）**, never
実機音 or a physical-hardware claim.

## Whole-catalog integration decisions to resolve with evidence

- Retain provenance for65 SS registrations, including byte-identical SS33/60,
  rather than silently merge source identities or claim65 distinct titles.
  PS has60 nonempty archive entries. These inventory counts do **not** themselves
  create a requirement to add or redesign SoundTest entries. Displayed names and
  internal IDs remain distinct evidence.
- Promote objectively supported composition correspondences from the long-source-
  phrase shortlist and actual menu/route observations. Do not keep them blocked
  merely for lack of60 individual clicks. Equally, do not infer a formal map from
  equal indices, title guesses, or one short numerical fragment score.
- PS14→SS31/32 is a technical test route. Actual No18『マジンガーZ』display and
  custom record31/32 state establish this test path, not a musical identity.
- For sources without a proved PS counterpart, first investigate arrangement-
  tolerant melody and original cue context. A bounded negative matcher result
  does not prove absence. Do not invent a destination, an extra access/menu
  feature, or additional user requirements from such a negative result. Escalate
  only an actual unresolved replacement decision, after objective evidence work.
- Produce a full-catalog media-layout contract, not a weakened size guard. The
  current full65 resident is4,018,176B within the4MiB loader contract, but the
  current single technical replacement does not free enough media space for it.
  Preserve all unaffected payloads, ISO ownership/ECC and CDDA geometry. Earlier
  historical full-BGM repack capacity claims need fresh evidenced mapping/layout.
- Canonical VAB admission remains51/14. New bus4 binary-EON/dry-control diagnostic
  pairs cover13 of the14 refused records without altering canonical admission;
  record10 live bus2 still refuses. Existing native bus1 EON itself is an
  approximation. No whole-catalog DSP equivalence or audio acceptance follows.

## Preservation / publication boundaries

The prior missing92-file set is not restored by name or manifest identity. The
new33-file reconstruction was explicitly approved and saved as commit
`72fb1b91eae322e7c5de8de0368c6cb627a52c9d`; keep it frozen. New native, diagnostic,
reference-recovery and mapping evidence is a separate closure with its own exact
positive manifest and separate external-save approval.

Local originals/media/audio/reference analysis is permitted. Full modified-media
uploads and raw-RAM exports remain denied; the SoundTest request does not silently
reverse those denials. No originals, BIOS, VAB/PCM, generated score/sample arrays,
media image, RAM/savestate or credentials belong in a source-save capsule. Bounded
on-screen debugger observations of a few status/code facts are not RAM dumps.
