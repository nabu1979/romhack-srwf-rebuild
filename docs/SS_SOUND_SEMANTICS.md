# SS F trial: source sound semantics

Scope: confirmed archive record 31, Sega driver `Ver-2.2.0`. This is a semantics
report, not a fidelity certification. `tools/ss_control_analysis.py` independently
reads the original tone bytes, validates the converted package/identity hashes,
and writes private `ss_control_semantics.json`. It does not mutate assets.

## Firm mappings

### Hardware LFO

Programs 4, 6 and 7 use hardware LFO at 6.15 Hz with pitch depth ±55 cents;
pitch waveforms are square, triangle, triangle and amplitude depths 0, 3, 12 dB.
Software PLFO is separate. The version-specific CC1 gate and new-note behavior
are established below; frequency/shape are not replaced with a generic sine.
[SCSP LFO specification](https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p04_26.htm)

### Envelopes and routing

Decode KRS as **four bits**, separate from loop-start-link; do not use a five-bit
mask that combines them. All trial regions have KRS 0, which is minimum scaling,
**not disabled** (15 disables it). EGHOLD and LPSLNK are preserved separately.
Raw SCSP rates are not interchangeable with SPU ADSR fields. Exact release times
require the hardware's rate/pitch model. [SCSP EG specification](https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p04_22.htm)

Effect routing is decoded as input select and input mixing level, not merely
"nonzero routing byte." Fifteen regions have nonzero input mixing levels. The
bank's mixer return levels/pans are also extracted. This does not reproduce the
loaded DSP program. [SCSP register map](https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p04_11.htm)

### Bend and pan

Instrument bend-range codes 0–12 denote semitones; 13 means two octaves.
[Sega sound tools notes](https://docs.exodusemulator.com/Archives/SegaDTSMirror/software/zipdocs/SOUND.pdf)

Compressed sequence bend values are represented as `(value - 64) * 128` in the
14-bit MIDI domain. The analysis combines this with each sounding instrument's
range. The actual range12 arithmetic and remaining final pitch-table quantization
are described below.
[VGMTrans sequence parser](https://github.com/vgmtrans/vgmtrans/blob/master/src/main/formats/SegSat/SegSatSeq.cpp)

The documented 128-to-32-step pan conversion and SCSP attenuation are decoded,
not replaced by generic equal-power MIDI pan. The actual driver's layer fallback
and explicit-channel override are established below.
[Sega sound API FAQ](https://www.infochunk.com/saturn/segahtml_en/faq/sbl/p02_10.htm)

## Timeline evidence and resolved configuration

All 1,712 notes have occurrence-ordered channel snapshots, selected region,
velocity/TL/volume bias, raw envelope and hardware-LFO metadata. Subsequent
controls list active gate-note occurrence IDs. Nineteen CC1 events and 92 bend
events occur while a note gate is active; onset-only snapshots are insufficient.

All notes have explicit CC0=0 and CC32=0 before onset and resolve to bank 0.
CC32 is the documented bank control. The compiler may resolve this trial's
unchanging zero bank setup at compile time while retaining evidence; it must not
generalize CC0 semantics to other values. [Supported MIDI controls](https://www.infochunk.com/saturn/segahtml_en/sndt/prog/drve/sndmidi.htm)

## Version-specific binary evidence

Sega documents a volume-algorithm change between 1.33B and 2.04. This trial uses
the verified 2.20 binary arithmetic below, not a 1.33 approximation. Ideal note
ticks do not reproduce the driver's approximately 2 ms processing granularity.
[Sega driver-development notes](https://docs.exodusemulator.com/Archives/SSDDV25/segahtml/sndt/prog/know/p02_10.htm)

The self-authored static formatter `tools/ss_analysis_m68k_static.py` was used
only to inspect the user's `SDDRVS.TSK`, SHA-256
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`.
No third-party disassembler or game driver was executed. Offsets below are file
addresses, also the code's absolute addresses. Interpretation is static evidence,
not yet an observed running-driver trace. Analysis refuses a different hash.

### Reset and persistence

Command 01 dispatch at 0x1b9e enters 0x1c1a. After stopping voices, its loop
0x1c74–0x1caa resets sixteen channel work areas of 32 bytes each: program=0,
pan-valid=0, bank-pointer=0, bend-word=0, CC7=127, CC11=127 and cached combined
volume=127. Full reset 0x1fe8–0x2066 uses the same defaults. This is NOT equivalent
to computing `(127*127)>>7=126`: the cache starts at 127, becoming 126 only when
one of those controls is actually received with value 127.

Pan-valid=0 means retain the tone layer's pan on note creation (0x34da–0x34f6),
not a forced General MIDI pan 64. A CC10 sets the validity bit and updates active
voices. The confirmed trial's layers all have pan0 (center).

The ordinary stop-voice routine 0x4f60 does not perform these channel resets.
Command 02 path 0x1cd6 likewise lacks command 01's reset loop. Do not generalize
fresh-start defaults to resume, second loop traversal, or stop-only restart.
The analysis profile is explicitly fresh command-01 start; current game command
history remains separate integration evidence. Sequence-volume is an external
command parameter, not CC7: the source plan explicitly assumes 128 and does not
claim that value was captured from running SRW F.

### Actual CC1 differs from published older advice

CC dispatch table at 0x2b5c maps CC1 to 0x2cc6. That routine doubles the input
byte, masks with 0xe0, then checks its sign bit before copying the tone layer's
LFO low byte or masking depths with 0x18. Thus this specific binary switches on
for **64–127**, off for **0–63**. The older [Sega development note](https://docs.exodusemulator.com/Archives/SSDDV25/segahtml/sndt/prog/know/p03_10.htm) statement “1–127 on” must not override this version-specific binary evidence. Trial value
14 is off; values 94–120 are on. This is a gate, never proportional depth.

The handler writes matching already allocated slots; it does not store a
persistent channel modulation setting. At every new note, 0x34ae–0x34c0 masks
wheel-gated LFO depths off independently of previous CC1. Future notes must not
inherit the last wheel value as their initial LFO state. Subsequent CC1 can turn
on that note's LFO. Waveform/frequency remain the tone's raw settings. Slots in
release may also be affected; the current active-note list covers gate duration
only and is not a complete release-tail allocation model.

CC0's table entry is 0x2c5c: it sets a diagnostic error bit, with no bank change.
CC32 maps to 0x19ac and updates the channel tone-bank pointer. All trial CC32
values are zero. Thus CC0=0 may be omitted from audio execution only with this
explicit error/no-audio-effect accounting, not as an assumed bank-MSB operation.

### Trial-specific exact integer gain plan

Velocity curve evaluation at 0x3536–0x35fa selects the encoded piecewise segment
and applies byte-width shifts/adds and saturation. `driver_v220_velocity` handles
only the actual trial table `[08,00,44,11,0d,62,1b,40,71,23]`; other tables refuse.
It preserves boundary discontinuities instead of smoothing them. Output zero is
promoted to one by the driver. This is not linear MIDI velocity.

For the normal audible-layer path (all trial regions), with velocity result V,
tone total level TL, signed instrument volume bias B:

- Q = 255 − TL + B; outside 0..255 is driver error 0x88, not silent clamping.
- Cached voice factor F = floor(V × Q / 256).
- On CC7/CC11, channel C = floor(CC7 × CC11 / 128); initial reset C = 127.
- P = floor(F × C / 64).
- Effective SCSP TL = 255 − clamp(P + sequence_volume − 128, 0, 255).

CC handlers 0x2d62/0x2d76 recompute active voices using their cached F. Note-on
path is 0x35fc–0x364e. These are attenuation-register values, **not linear output
amplitude**. A PS1 implementation must map SCSP TL attenuation to gain before
using SPU voice volume, retaining the separate direct-pan/send routes. This
work does not certify DSP equivalence or envelope time constants.

Pitch bend range12 follows 0x3026–0x30c2: signed14bit input divided by4, then
adds half of that result, stored in 1/256-semitone units. For the compressed
trial events (multiples of128), this exactly yields `(value−64)*12/64` semitones,
without fractional truncation. The final SCSP pitch register uses private tables
at 0x3c34/0x3cf4; PS1 pitch remains the documented compensated/quantized trial plan.

### Deliverable and tests

`tools/ss_control_analysis.py` emits 1,712 occurrence-ordered note snapshots and
all controls into `private/ss_control_semantics.json`, including exact curve
output, cached factor, channel combined volume, effective TL under explicit
sequence-volume128, layer-pan fallback, zero-centered initial bend and LFO
note-on reset. Source archive/package identity and driver hash are checked.
Fifteen synthetic assertions include curve boundaries and all128 velocity
values, CC1 threshold, volume-cache reset distinction, zero-expression mute,
and error0x88 refusal. These tests validate the authored algebra, not original
hardware execution. Remaining implementation gates: live per-voice control
updates, LFO and envelope evolution, release ownership, DSP approximation,
second-traversal control state and original game sequence-volume commands.

## Bounded envelope approximation plan

`tools/ss_envelope_plan.py` produces private `ss_envelope_plan.json` and
`ss_envelope_compact.json`, not audio. All 21 regions use D1R=0, DL=0, KRS=0,
EGHOLD=0, LPSLNK=0. Seven regions have D2R=0 (flat sustain); remaining D2R
values span 2–12. Programs 4/6/7 use AR20/16/25, other programs AR31. Minimum
KRS still makes rate depend on pitch. The original driver's pitch lookup tables
supply note-on OCT/FNS including bend/fine tuning rather than an assumed root.

The primary Sega manual establishes topology but does not supply the full
millisecond rate function. The planner explicitly uses the published
[MAME SCSP reference model](https://github.com/mamedev/mame/blob/master/src/devices/sound/scsp.cpp)
as a numerical approximation, **not measured original hardware evidence**.
Only its numerical behavior is referenced; no emulator code is installed or run.
The authored SPU rate calculation follows
[psx-spx hardware-test documentation](https://psx-spx.consoledev.net/soundprocessingunitspu/).
Fitting measures attack-to-peak, sustain-to−20dB and release-to−60dB timing.

Across 1,712 notes, 125 `(sample_id,key)` records suffice for the first traversal;
there are 27 unique ADSR pairs. No observed onset bend causes conflicting pairs
for the same key. The compact layout needs 750 bytes (125 × 6), excluding header.
Worst timing differences **against the reference model**, not Saturn hardware:
attack 1.937 ms; sustain threshold 1.067 s; release threshold 0.739 s. Worst
nonzero-target relative differences are 7.09%, 9.23%, and 29.52%, respectively.
Long slow-decay thresholds explain the large absolute sustain difference.

This is a usable approximate parameter proposal, not fidelity approval. Initial
attack amplitude and complete curvature differ; fitted endpoints do not bound
waveform error. The SPU's decay transition uses maximum sustain threshold and
slow decay to limit a possible transition decrement to 8/32768 and delay to
16/44100 seconds. Release's −60dB endpoint is not hardware envelope-off: retain
voice ownership until actual release completion. Live bend/rate interactions,
second traversal and DSP remain separate. Eight synthetic assertions pass;
package hashes/identity and the original driver hash are checked before fitting.

### Release-tail voice budget (software-envelope alternative assessment)

`tools/ss_envelope_voice_budget.py` counts the first traversal using the same
source-reference rate model, with completion rounded upward to 60 Hz. It does
not implement a software-envelope playback route. Gate-only peak is 16 voices.
Retaining every tail to absolute EG −60 dB requires 65 voices, or 66 when the
threshold is relative to each key-off level. Freeing all nine no-loop samples
at PCM exhaustion reduces these bounds to **51 / 52**, still above both PS1's
24 hardware voices and Saturn's 32. No-loop end times integrate explicit bends;
those regions have no pitch LFO. Runtime must actually free ended samples to
use that bound. A hypothetical same-channel/key retrigger-tail cut still peaks
at 34 and is not asserted to reproduce the original allocator.

Therefore a 60 Hz software envelope cannot by itself solve voice allocation.
It also needs an explicit release-tail stealing/culling policy, an actual BGM/SFX
reservation and measured audible-error assessment. These are model budgets,
not evidence that the original game actually played 51 simultaneous voices.
The original allocator necessarily reuses slots before these independent tails
finish. Private `ss_envelope_voice_budget.json` records the peak occurrence IDs;
two interval-sweep assertions pass. Full mix attenuation and DSP are not used
in this count, so it is not an audibility-based voice-stealing metric.
