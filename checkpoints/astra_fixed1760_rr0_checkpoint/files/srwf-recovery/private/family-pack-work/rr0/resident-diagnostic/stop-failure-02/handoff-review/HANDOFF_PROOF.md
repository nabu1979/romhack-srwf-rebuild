# Positive foreign-bank handoff — bounded result

2026-10-30 UTC. Analysis only. No frozen source/build/media changes; no GUI, state export, repository, installation or upload.

## Supported result

An authenticated new native assignment on the same physical voice can retire the **old bank's physical-reader hazard without waiting for the foreign voice's ENVX to become zero**. The necessary evidence is a positive consumed KON for that new epoch, source/run continuity, and confinement of the new voice's sample addresses to its authenticated new allocation. Merely changing the native record VAB is insufficient. Nor is different loaded VAB + consumed KON +8 by itself a universal address-confinement proof.

Pinned DuckStation `dd4a0eb77`, `spu.cpp` SHA256 `275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`:

- `Voice::KeyOn` replaces current_address with aligned hardware start, resets the sample counter, clears decoder history, sets has_samples=false, clears loop-ignore, and sets delay4. There is no asynchronous old-voice ADPCM fetch queue left to complete after this operation.
- The only ordinary decoder RAM read in `SampleVoice` uses current_address when has_samples=false. After new KON, that address is the new start; after delay, decoded blocks and sequential/loop progression belong to the new sample when its address graph is confined.
- Eight fresh qualified samples after the exact consumed-new-KON receipt cover the four-sample startup delay and first decode. Cached arithmetic/interpolation is not an old-bank RAM read. Foreign ENVX may remain positive: this is bank-memory handoff, not a silence certificate.
- **KeyOn does not reset the repeat-address register.** The authenticated native KeyOn→Flush instruction probe writes start but not repeat. A synthetic new one-block repeating sample without loop_start reads the inherited old-bank repeat target at sample12, despite all new-KON/8-sample conditions. `handoff-checks.json` records that counterexample. Thus the repeated target/address graph must be covered explicitly.

## Authenticated original menu-bank candidate

The exact original ISO was authenticated through the existing read-only disc helper. `SE.BIN;1` SHA256 is `018a62ed7202c34cdf9b0f619ed7fc02de31bfa7d8f99d638e735fe2b1c1da86`. Cache0's VAB at the confirmed archive location is version7, programs39, tones39, samples29, with VH22560 + VB91104 = declared113664 bytes.

All29 sample address graphs are confined without using the inherited repeat address. Thirteen terminate normally and sixteen have confined loops. Every sample visits a local loop_start before any end/jump. Noise-enabled behavior is also confined: even where end+mute does not switch the voice Off, the jump target has already become local. Arbitrary legal pitch/modulation cannot skip an ADPCM block fetch; a counter crossing advances one block, so it cannot skip the certifying loop_start.

None of the29 samples has loop_start in its first block. The first loop_start occurs at block1..286. Requiring hardware repeat to be inside the new bank immediately after8 samples would therefore be an unnecessary early rejection for many cues. It may be used as a conservative **later** handoff condition, without waiting for ENVX0. Alternatively, authenticated cache0 sample closure proves this assignment never dereferences the inherited old repeat target, even before that target is overwritten.

A conservative implementation can require both new hardware start and repeat to be inside the authenticated new allocation at handoff, combined with the static closure certificate. This also removes the dormant old repeat pointer before any later differently sourced assignment. If retiring earlier using current-sample closure alone, explicitly retain the normal-source confinement assumption for later assignments until repeat is overwritten; do not silently promote the current-sample proof into an arbitrary future-bank proof.

## Native source-address binding

A controlled actual-original KeyOn probe resolves VAG sample1/2/3 through selected VAB program-table halfwords at entry0+12 / entry0+14 / entry1+12, respectively; ordinary Flush writes that resolved start to the hardware start register. The native table is a source of absolute sample-start units, not a proof of source file identity by itself.

For the bounded cache0 handoff, capture and revalidate:

1. Original allocator-observed physical epoch and successful native post-KeyOn mask/record metadata.
2. Different target VAB, loaded flag1, header/allocation identity and generation, and actual cache0 admission (not merely the numerical VAB0 ID).
3. New native sample-table/start entry matching a certified sample offset in the allocation; alignment and extent must be valid.
4. Exact ordinary Flush KON receipt for that same epoch, native/hardware pending masks drained under existing exclusion, and a fresh clock baseline after consumption.
5. At least8 fresh qualified samples; same new epoch/source/generation and no intervening unqualified onset or address writer. Optionally require the later hardware-repeat-in-new-allocation condition above.

Only the old bank's physical-reader bit is retired. Do not acquire a foreign ownership token, stop the SE, change its envelope or clear unrelated sticky faults. New same-old-bank assignments must continue to create/retain their own bank hazard normally.

## Limits and artifacts

`menu-bank-closure.json` contains only layout metadata, per-sample hashes and closure booleans; no audio or ROM payload was exported. Both noise modes were checked. `check_menu_bank.py` re-reads/authenticates the original in memory. `check_handoff.py` combines actual original instruction probing with the explicitly synthetic address-state counterexample.

The actual runtime menu cue/cache/program has not been captured in this review. Therefore cache0's static certificate is positive evidence, not a claim that media02's precise foreign cue has already been runtime-bound to it. That binding is the remaining bounded integration obligation, not a reason to wait indefinitely for the foreign envelope to silence.
