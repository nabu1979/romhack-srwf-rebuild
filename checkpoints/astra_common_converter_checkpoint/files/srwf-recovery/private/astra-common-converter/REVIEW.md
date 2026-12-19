# Astra independent review / F common-converter checkpoint

2026-10-29. Local source stage only. Reviewed repository `nabu1979/romhack-srwf-rebuild` main **7daa5e76b01210c6d666d414beec0aed031074bc** and its README through the connector. The latest user direction is **F first, common mechanical conversion**; the older README paragraph deferring catalogue implementation does not override that later instruction. Existing v006/v007, Colab, original source tools, fixed candidates and media were not modified.

## Conclusion

Proceed with a shared compiler and explicit feature backends, not manual per-song profile source editing. The original driver's interpretation can be generalized without inventing new musical requirements. Do not make global 501Hz note dispatch, complete physical-idle rollback, exact original CPU-load jitter, or additional user audition of the unchanged Mio comparison prerequisite to F conversion. Keep real 60Hz collision, modulation, DSP and voice-competition limits visible; do not call a syntactically generated file an audible success.

**65 is the number of SS BGM registrations, not yet a deduplicated title count.** SS31 is the confirmed Mio title. PS14 is a technical battle-cue replacement slot, not an established original SS31→PS14 song identity. Formal PS F cue mapping is a separate active task; ordinal matching is not used here.

## Measured progress

| Stage | Frozen previous batch | Exact semantic extension | Explicit feature/sample candidates |
|---|---:|---:|---:|
| Registrations visited | 65 | 65 | 65 |
| Sample + first/steady streams generated | 62 | 62 | **65** |
| Region/key profile generated | 9 | **17** | **64** |
| Staged VAB generated | 9 | **15** | **50** |

Exact-extension assets: `common-exact-batch-v2`. Successful VAB registrations are **0,17,27,30,31,33,37,38,39,43,44,48,55,60,64**. The 17 profile count includes32/40, whose active DSP bus4 still prevents staging under the old effect policy.

Candidate assets: `common-candidate-batch-v3`. All65 sample/stream stages succeed; **268,911 first+steady layer notes** and all controllers/silent timers are preserved. The previous62 sample banks are byte-identical. New7/8/61 waveform conversions are separate explicit candidates, not accepted defaults. Of50 VABs,26 pass current C profile ABI unchanged;24 require a generalized LFO backend. ABI compatibility is not audio quality.

Current candidate refusals: **record9** needs RR0 one-shot release semantics; **10,18,23,32,35,40,41,45,46,49,52,53,54,62** use live DSP input2/4 without an established PS effect mapping. The candidate D1 fits and LFO state/cadence have additional warnings even when asset generation succeeds.

### Verification already completed

- Shared API exactly reproduces old9 profile C text, keyfits, native maps and VAB bytes. All65 reachable-definition pruning preserves every note/controller/silent timer and group structure.
- Exact15 profiles: existing C `slp_init`, SFSC decode, first plus two steady traversals,87,150 notes and **1,394,400** onset/phase value calculations pass. Existing31 layer unit tests pass.
- Velocity: original68000 driver directly executed by the fixed approved core, **316,192** cases agree; old128 values unchanged. Five source registrations cease being rejected for velocity.
- Source LFO:16,777,216 pitch cases,8,192 amplitude cases,32,768 advances,200,000 source samples,20,000 Python/C comparisons and100,000 rational pitch cases agree. MIPS-I object2,004B, no unresolved symbols. This is source arithmetic validation, not target cadence/audio validation.
- Source envelope:444 original-RunEG trajectories / **102,879,392** samples agree.9,951 old keyfits unchanged,359 new region-key candidates,2 old RR0 refusals preserved.

## Implemented modules / design decisions

`common_pipeline.py` separates parse/plan, source-feature inventory, sample encoding, pitch+stream packing, profile fitting and VAB staging. `run_batch.py` preserves stage/type/reason for failure and continues unaffected registrations. There is no generated Python source by record-specific string replacement. Reachability pruning removes definitions unused by both first and steady traversals; it never drops an audible note. The unchanged sample cache is optional and hash/geometry verified; omit `--reuse-samples` for complete regeneration.

### Exact semantic improvements

- `velocity/velocity.py`: all five actual source table families, exact byte/word arithmetic and saturation, same old callable API.
- Gated-LFO elimination: a region must be gate-masked at every new note, and no CC1 bit6 ON may occur anywhere on any used channel in either traversal. This stronger condition covers release and loop carry. No source phase or sound is approximated to remove these inactive depths. Unsupported-LFO reasons reduce87regions/42registrations→51regions/28registrations.
- `effects/effects.py`: a DSP input is discarded only when no one of128 original MPRO instructions can read its MIXS address through IRA. All65 microprograms leave input0 unread. Source coefficients or mixer changes cannot create that absent input read; an MPRO rewrite invalidates the proof. Live2/4 is not mapped to EON blindly. A zero tone mixer return is not proof of silence: original host command88 can override it.

### Sample candidates

- **7:** Four first-traversal key100 notes exceed the SPU pitch range. An exact source interpolation/alias-preserving, constant-pitch one-shot prerender adds864B at target pitch4096. The other3,347 notes/pitches and original bank prefix are unchanged; the source unity/key used for envelope fitting is retained. SPU Gaussian/actual audio remains unverified.
- **8:** Zero LSA/LEA is not an empty or corrupt waveform. Raw source Sound RAM addressing continues. Existing original tone bytes contain11,520 bytes beyond SA; a new120s original-driver capture observes six matching notes, maximum gate10,716 samples, unchanged pitch/EG/LFO/geometry through release bound. Independent source release bound16,370 samples gives conservative observed span6,774B. The candidate encodes the existing finite11,520B source suffix, without inventing later RAM. This is explicitly conditional finite evidence, not an infinite full-game guarantee. Target envelope/sample-end safety remains part of playback verification.
- **61:** Unfolded pingpong models reverse fraction `63-f` and the actual LEA guard, not naïve reversed PCM.3,091,173 source outputs agree with the separately native-tested boundary model.1/2/4/8x storage options are measured;8x trial uses149,296B for the expanded sample, total bank156,624B, maximum pitch error0.02651cent. Matched-phase codec/interpolation SNR and actual-phase drift are reported separately. Target interpolation in this diagnostic is linear, not PS Gaussian. The new real-audio worker uses8x only as an explicit trial candidate.

### Envelope and LFO choices still open

Direct source D1→native decay fitting is not sufficient for all shapes:117 keys have a transition below the minimum native SL;102 have D1 durations exceeding native decay at that SL. Candidate data retain these structural warnings. Conditional dead-D2 classification can instead express D1 as sustain where no note reaches the transition; the tightest demonstrated condition is source service interval<172.2116 samples with1470-sample gate extension. That condition is not assumed universally from nominal88samples. No empirical quality threshold was invented.

RR0 is not simply “ignore KeyOff” for every envelope: it freezes the current source level. Current record9 exceptions are two plateau-reaching one-shots, a deliberately narrow runtime marker. Ordinary released-tail tokens cannot be reused for a still-live hold. A separate held-live lease must preserve native steal behavior, force-stop/pause handling and bank lifetime. Design: `envelope/RR0_RUNTIME_DESIGN.md`; implementation continues separately in `runtime_rr0/` and is not part of this checkpoint.

The old LFO API carries a wrapped6.15Hz phase and cannot recover another frequency's elapsed phase. The new exact source evaluator requires explicit counter/timer state. Existing depth4 approximation is roughly±55cent, whereas the examined native source calculation is around±27cent: do not silently change the accepted baseline. Physical SS32-slot and PS24-voice allocation histories also differ; phase policy must be explicit.

**Record14** has a172.265625Hz square pitch LFO in one region, three long notes and live bend.60Hz updates alias it. Baking one waveform then applying target pitch bend also bends its LFO frequency. This is a specific feature implementation question, not justification for reopening global new-note/rollback requirements. The next candidate is an owned-voice pitch-edge updater separated from KON/allocation/global Flush.

## Scope and next steps

1. Keep the exact15-profile baseline and the candidate50 separate. Verify one narrow new sample case in the actual native path: record61 needs neither new envelope topology nor active generalized LFO, and its62 notes/992 C phase values pass. Sample-bank extent and resident-loader chunk capacity are separate allocations and must both be checked.
2. Implement RR0 held one-shot semantics; add persistent explicit LFO state and source pitch lookup; validate the fast square-edge strategy without changing the native allocator. Do not treat source-host unlimited-voice synthesis as a PS SPU contention test.
3. Measure source bus2/4 contribution with full/dry/selected-return reference variants, using per-record original mixer plus actual host overrides. Representatives32 and40 exercise different programs; return4/5 must not be guessed off.
4. Continue formal cue mapping and multi-profile media integration separately. F Final remains out of scope now. User audition is reserved for meaningful grouped quality choices, not every technical intermediate.

The measured original-driver37 delay0.312925s over120s belongs to CPU/ISR scheduling variation; nominal musical tempo is distinct. Do not warp each song by an empirical factor or demand exact original-load wall-clock behavior without a user requirement.
