# Opt-in RR0 profile bundle helper

`rr0_profile_candidate.py` safely couples the **already compiled gate lowering**
to record9 profile generation. It does not expose an RR0 `(env,pitch)` fitter or
modify exact mode, the old nine profiles, common pipeline source, or frozen stages.

## Minimal integration

`example.py:prepare()` demonstrates construction from the existing verified
record9 parse + reachable plan + unchanged sample cache. It constructs the source
eligibility certificates and uses the parent-selected conditional target contract:

```python
contract = TargetContract(
    target_callback_min_samples=735,
    kon_to_koff_delay_max_samples=1470,
    extra_callback_margin=0,
)
lowered, proof = compile_gates(original_plans, region_certificates,
    loop_start_tick=header['loop_start_tick'], end_tick=header['end_tick'],
    max_increment=max(increment(t, header['ppqn']) for _, t in tempo_segments),
    contract=contract)

bundle = build_candidate_profile(common_pipeline.profile,
    candidate_mode='conditional-candidate', record=9,
    tone=tone, bank=bank, driver=driver,
    original_plans=original_plans, lowered_plans=lowered,
    lowering_certificate=proof, region_certificates=region_certificates,
    samples=samples, adpcm=adpcm, pitches=pitches,
    header=header, tempo_segments=tempo_segments,
    force_release_policy=FORCE_STOP_FASTEST_LINEAR_SHIFT0,
    envelope_fallback=common_envelope.timing_plan,
    velocity=driver_v220_velocity,
    allow_extended_lfo=True, eliminate_disabled_lfo=True)
verify_candidate_bundle(bundle)  # again immediately before staging/writing
```

`header` has `program_count`, `ppqn`, `loop_start_tick`, `end_tick` exactly as
`layer_note_stream.pack` requires. Header, tempo segments and original plans must
come from the verified common source parse; do not fabricate a different score
clock. Region certificates use **current reachable IDs**; `source_region_id`
retains original identity. The full key-pitch dictionary is passed unchanged.

Return values:
- `bundle['profile']`: common profile result, including C/keyfits/mapping.
- `bundle['streams']`: first/steady SFSC, groups, silent sidecars and profile.
- `bundle['lowered_plans']`: the same certified plan used by both builders.
- `bundle['certificate']`: explicit policy/timing limits, source identities and
  hashes binding the profile, plans and all stream/group/silent artifacts.

Use this bundle's streams, **not** the original unlowered streams. It is suitable
for a separate record9 wrapper; other64 records need not route through it. A
candidate v4 batch may stage a VAB using `bundle['profile']['keyfits']` only while
retaining this matching bundle certificate. Recheck the bundle immediately
before staging; subsequent mutations or mixed-generation streams invalidate it.

## Guards and selected candidate policy

Admission requires exact record9 tone/driver hashes; all and only known source
regions0/key36 and9/key60; exact source topology, modulation and fixed pitch;
actual hashed converted ADPCM terminal geometry; and source AR31/key-scale0.
The frozen compiler is hash-checked and rerun. Provided lowered plan and complete
compiler proof must match that replay. Exact mode, keyfit-only admission, altered
source/sample/pitch, missing/mutated proof, and missing policy fail explicitly.
The in-memory envelope callback exists only during the checked profile build and
must consume each known RR0 key exactly once. All other envelopes use the supplied
fallback unchanged. Output has a consistency digest; this is **not** a signature,
external authority, physical timing certificate or user approval.

The force-release policy is required and has **no default**:

```
force-stop-fastest-linear-shift0-v1-candidate
```

It constructs ADSR1=`0x0CFF`, ADSR2=`0x5FC0`:
- Attack is the existing AR31/scale0 timing candidate: source18 samples vs target
  host-model19; the existing small native decay transition remains approximate.
- Sustain uses the existing all-ones held sustain setting, not RR31 release.
- Release bits select **linear shift0**, solely an explicit **force pause/stop/
  cancel policy**. The host envelope model reaches zero from full scale in2
  samples; actual KON/KOFF latency/SPU timing is not thereby proven.
- Ordinary musical KOff is delayed until the conditionally proven sample-silent
  bound. Therefore this is **not source RR0 fitted to a finite release**.

Fast forced release may click. No source equivalence, hearing-quality acceptance,
force-stop acceptance, or runtime/native SE coexistence follows from generating
these words. Both `physical_timing_accepted` and `audio_accepted` remain false.

## Verification and remaining contract

`python3 -m unittest -v test_rr0_profile.py`:10 passing tests. Actual record9 common
profile construction produces25 regions/160 keyfits; the other158 keyfits match
fallback results exactly. The unchanged legacy fitter still rejects both RR0
inputs. Refusal tests cover exact/other record, missing/default/unknown policy,
missing proof, unlowered/modified gates, modified contract, terminal corruption,
fixed-pitch mismatch, missing key consumption and stale profile/stream/plan or
certificate artifacts. `python3 example.py` emits bounded metadata only.

For `P=735,H=1470,extra=0`, the frozen compiler derives region0 duration≥271ticks,
K≥15 callbacks, and region9 duration≥414ticks, K≥23. Actual total permitted
relative displacement is2121/1785 output samples, leaving651/315 samples beyond
**declared**H. Those leftover margins do not turn H1470 into a measured fact.
The prior stage's exact C-clock tests cover this equivalent two-callback-margin
schedule; physical onset/end/queue timing and real playback remain separate.

No final VAB, PCM/ADPCM copy, score file, media, GUI capture or external save is
performed here. Profile/stream objects exist in memory for tests; only source,
hash metadata and bounded test reports are included in this stage manifest.
