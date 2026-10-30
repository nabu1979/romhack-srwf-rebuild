# Original F SoundSelect cue mapping — static evidence

Confirmed 2026-10-30 UTC. Read-only analysis of the privately supplied original PS F executable; no original executable or audio bytes are included here.

## Input identity

- Input: `private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27`
- SHA-256: `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`
- Size: 1269760 bytes.
- PS-X EXE load address: `0x80010000`; payload file offset: `0x800`.
- Address translation: `file_offset = RAM_address - 0x80010000 + 0x800`.

## Result needed by the internal family test

- Displayed **No17 → logical cue17 → archive17**, assigned SS record14 in the internal family test pack.
- Displayed **No24 → logical cue18 → archive18**, assigned SS record61 in that pack.
- **No21 → logical cue13 → archive13**, not archive17. Therefore a No21 capture cannot establish record14 playback in that pack.
- Test-pack assignments are not the original game's music identities. Runtime confirmation remains necessary before labeling captures.

## Code and data flow evidence

SoundSelect uses a two-byte record table at `0x8012ca74`: first byte is the logical BGM cue, second byte is the text-label ID. There are 53 entries, followed by the `ff ff` terminator. The selection cursor is at `0x80145820 + 0x596` (`0x80145db6`). Displayed numbering below is cursor + 1, corroborated by GUI observations No18→archive14, No19→archive15, No20→archive16.

- `0x800e3958–0x800e395c`: construct `s1 = 0x8012ca74`.
- `0x800e39a0`: load the selection cursor from `0x596(s0)`.
- `0x800e39a8`: multiply cursor by two.
- `0x800e39ac–0x800e39b0`: add table base and load cue byte into `a0`.
- `0x800e39b4`: call command-enqueue function `0x80054258`; delay-slot instruction at `0x800e39b8` shifts cue left by 16.
- `0x800e3a4c–0x800e3a78`: increment cursor, read the next two-byte entry and reject cue `0xff`, confirming record stride and termination.

Logical-to-archive translation uses the byte lookup at `0x80127164`:

- `0x80054414`: complete address construction for `0x80127164`.
- `0x80054418`: load logical cue from control block offset `0x148`.
- `0x80054428–0x8005442c`: index this table and load archive ID into `a0`.
- `0x80054430`: call `0x80055ff0` with that archive ID.
- Table entries for logical cues17 and18 are identity mappings.

A superficially similar instruction at `0x80084834` constructs `0x80167164`, **not** `0x80127164`; it is not evidence for the SoundSelect cue map.

## Complete original SoundSelect mapping

These are numeric observations, not inferred song titles. The existing list exposes 53 distinct archive IDs. This does not imply all nonempty archive entries are selectable here, nor establish any requirement to extend the original UI.

| Displayed No | Logical BGM cue | PS archive index | Text-label ID |
|---:|---:|---:|---:|
| 1 | 49 | 45 | 88 |
| 2 | 53 | 49 | 89 |
| 3 | 50 | 46 | 90 |
| 4 | 57 | 53 | 91 |
| 5 | 0 | 0 | 92 |
| 6 | 1 | 1 | 93 |
| 7 | 2 | 2 | 94 |
| 8 | 6 | 6 | 95 |
| 9 | 10 | 10 | 96 |
| 10 | 5 | 5 | 97 |
| 11 | 11 | 11 | 98 |
| 12 | 3 | 3 | 99 |
| 13 | 9 | 9 | 100 |
| 14 | 4 | 4 | 101 |
| 15 | 8 | 8 | 102 |
| 16 | 7 | 7 | 103 |
| 17 | 17 | 17 | 104 |
| 18 | 14 | 14 | 105 |
| 19 | 15 | 15 | 106 |
| 20 | 16 | 16 | 107 |
| 21 | 13 | 13 | 108 |
| 22 | 19 | 19 | 109 |
| 23 | 20 | 20 | 110 |
| 24 | 18 | 18 | 111 |
| 25 | 33 | 29 | 112 |
| 26 | 12 | 12 | 113 |
| 27 | 21 | 21 | 114 |
| 28 | 22 | 22 | 115 |
| 29 | 23 | 23 | 116 |
| 30 | 24 | 24 | 117 |
| 31 | 26 | 26 | 118 |
| 32 | 25 | 25 | 119 |
| 33 | 34 | 30 | 120 |
| 34 | 35 | 31 | 121 |
| 35 | 27 | 27 | 122 |
| 36 | 32 | 28 | 123 |
| 37 | 36 | 32 | 129 |
| 38 | 52 | 48 | 130 |
| 39 | 38 | 34 | 131 |
| 40 | 39 | 35 | 132 |
| 41 | 40 | 36 | 133 |
| 42 | 44 | 40 | 134 |
| 43 | 41 | 37 | 135 |
| 44 | 42 | 38 | 136 |
| 45 | 43 | 39 | 137 |
| 46 | 45 | 41 | 138 |
| 47 | 47 | 43 | 139 |
| 48 | 55 | 51 | 140 |
| 49 | 46 | 42 | 141 |
| 50 | 54 | 50 | 142 |
| 51 | 51 | 47 | 143 |
| 52 | 56 | 52 | 144 |
| 53 | 58 | 54 | 145 |

## Validation boundary

Static table extraction verified 53 entries, uniqueness of the 53 mapped archive IDs, termination, and the required No17/No24 mappings. No game binary was modified or executed by this analysis. Actual playback, voice/SE coexistence and correct test-record activation require separate runtime evidence.

## Follow-up: numeric rendering and seven omitted nonempty archives

Direct rendering evidence confirms the displayed one-based numbering independently of GUI observations: `0x800e385c` loads cursor into `a2`; `0x800e3864` calls `0x800702cc` with delay-slot `0x800e3868: addiu a2,a2,1`. The following text rendering reads the second byte of each table record from `0x8012ca75 + cursor*2` (`0x800e387c–0x800e3898`).

The original nonempty-archive inventory minus the 53 SoundSelect archive IDs is exactly **33, 44, 55, 56, 57, 67, 68**. None has a whole-payload SHA-256 duplicate among the other archive entries. Metadata below comes from existing `mapping-inventory/generated/ps-archive.json` and `ps-sequences.json`; raw event ticks are not wall-clock audio durations and do not account for runtime loops.

| Omitted PS archive | Note-ons | Last event tick | PPQN | Sequence bytes | Whole-payload duplicate |
|---:|---:|---:|---:|---:|---|
| 33 | 634 | 34586 | 480 | 5204 | None |
| 44 | 57 | 5872 | 480 | 576 | None |
| 55 | 1923 | 97680 | 480 | 21944 | None |
| 56 | 2304 | 82557 | 480 | 17444 | None |
| 57 | 1486 | 67197 | 480 | 15996 | None |
| 67 | 7 | 9600 | 480 | 1296 | None |
| 68 | 20 | 23040 | 480 | 1528 | None |

Existing `mapping-inventory/reports/REVIEW_TABLE.md` explicitly says PS67/68 gameplay roles are not established and must not be silently discarded or labeled sound effects. No independently established titles or gameplay roles for these seven were found in this bounded pass. In particular, the omitted set must not collectively be called stingers: 55–57 contain substantial sequences.

The inspected selection handler `0x800e38cc–0x800e3a94` traverses the static list directly, with decrement bounded at zero and increment bounded by the `ff` terminator. No per-entry unlock/filter test is present in this path. Playback has queue/state checks, but these do not change list membership. This bounded analysis does not prove the absence of table mutation elsewhere; global write-reference tracing was not completed. No additional UI feature or expanded scope should be inferred from these omissions.

## Bounded mutation/reference check

An aligned whole-EXE-payload scan for direct `addiu`/`ori`/load/store address operands ending in `ca74` or `ca75` found exactly three candidates, all verified as reads/address construction: `0x800e3884` (label access), `0x800e395c` (playback lookup) and `0x800e3a60` (next-entry boundary lookup). Searching the complete file for literal 32-bit pointers `0x8012ca74` / `0x8012ca75` found none. A broader low-half scan across `ca70..cae0` in the code region found the adjacent dispatcher table at `0x8012cae0`, not a write to this list. `0x8012cae0` is immediately after the 53 entries and terminator; function dispatch includes the SoundSelect handler at `0x800e38cc` (pointer slot `0x8012cb10`).

Inspected setup/render range `0x800e35d0–0x800e38c8`: resets the selected-playing-cue sentinel at `0x80145db7` to `0xff`, updates control selection, renders current selection number and label from the fixed table. It does not construct an alternate music list or write the cue table. Together with the selection-handler inspection, this is strong evidence that the original normal SoundSelect path uses this fixed 53-entry list rather than a visible per-song unlock filter. It is not an exhaustive proof against arbitrary indirect writes, overlays or external runtime alteration. Names for omitted archives remain unconfirmed; the table has no label entries for those seven, so labels cannot directly supply their names.
