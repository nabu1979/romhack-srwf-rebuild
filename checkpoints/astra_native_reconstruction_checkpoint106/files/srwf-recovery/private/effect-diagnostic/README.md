# F live-bus4 diagnostic policy — not canonical admission

Local engineering only. The accepted earlier record32 v5 audio survives, but its
lost source/asset policy was **not** recovered. These are newly named diagnostic
approximations, not a claim of identical old-v5 bytes or SCSP DSP reproduction.

## Policies

- `live_bus4_binary_native_eon_diagnostic_v1`: live source bus4 goes to the existing
  native binary EON effect alongside the pre-existing bus1 approximation.
- `live_bus4_dry_control_diagnostic_v1`: same candidate with only live bus4 sends
  disabled, for a controlled comparison. This is not an all-dry song.
- Proven unread inputs remain dry. Source level zero remains dry. Live bus2 and
  all other unreviewed live buses still refuse. No source tone bytes are rewritten.

Both lose the independent bus4 DSP transfer function/returns, send gains and DSP
state/timing. Neither changes native global profile, depth or work RAM; neither
forces SE dry. This preserves the *policy boundary*, not proof of SE coexistence.
No PCM, source score/tempo, pitch, EG, gain, native priority or LFO code is changed.

## Finite results

`generated-v2/report.json`: all65 candidates checked before and after against
canonical identity `2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab`.

- All51 previously admitted VHs are byte-identical under both policies.
- Explicit local pairs produced for records18,23,32,35,40,41,45,46,49,52,53,54,62.
- Record10 live bus2 still refuses. **Canonical admission remains51/14**.
- Every pair differs exclusively in the mode bytes of source live-bus4 regions.
- Both first and steady layer-note coverage rechecked using the saved VAB builder.
- Ten synthetic policy/routing/rejection tests pass (`unit-tests.log`).

Record32 uses source region7/program4 (reachable region6/native program5).
Only VH offset4641 differs, `04` versus `00`; PCM SHA256 remains
`bc904d5a3bb7f34228f5d3a44e8dbe381e97c51e9aa76180dae4b7f5afc6331d`.

- `generated-v2/record-32/bus4-eon.vh`: 12,320B,
  `43b0a73a97459fc601446858e2d08f259aa4d2bfe386f46cec6e5b0da05d8472`.
- `generated-v2/record-32/bus4-dry-control.vh`: 12,320B,
  `1f71d7f9f464c35ecbf23944ca7a89ff41cdf24b8f83be5d706f11b198160873`.
- VB is the unchanged canonical record32 `samples.adpcm`, 110,112B.

Generated VHs/PCM/references remain private and are not source-save payloads.
No diagnostic policy has been adopted into canonical converter or wholecatalog
runtime. The next evidence is same-driver record32 standard-DuckStation capture
against the surviving user-accepted v5 PCM, not another assertion of equivalence.

```sh
python effect_diagnostic.py --out generated-fresh
python test_effect_diagnostic.py
```

Fresh outputs required; Python optimization is refused. Output paths cannot escape
this private stage. Existing stage outputs and canonical inputs are never edited.
