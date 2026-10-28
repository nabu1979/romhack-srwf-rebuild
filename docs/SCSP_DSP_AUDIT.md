# 試験曲DSP経路の静的監査

確認日: 2026-10-28。対象はユーザー確認済み試験曲のSS BGM archive record31。
原本のDSP byte列はGitへ保存しない。`tools/ps1_analysis_scsp_dsp.py` は原本を読んで
構造をprivate JSONへ出すだけで、DSPを実行・移植するものではない。

## 確認できた構造

- DSP領域は1,344 bytes（0x540）、ヘッダ名は `fx2.EXB`。
- 先頭0x40後は、COEF64 halfwords（offset0x40）、MADRS32 halfwords（0xc0）、
  reserved gap、MPRO128 instructions×8 bytes（0x140）の配置に一致。
- 入力として読むMIXSは1と4。EFREGへのwriteは0、1、4、5。
  mixer側では0..5が有効だが、このmicroprogramは2/3を書かない。
- 試験曲のeffect send付き829/1,712 notesは全てISEL1。
  ISEL4への直接sendはこの曲の解析済みtoneにはない。
- MIXS1の入口はstep0、EFREG0/1へのwriteはstep23/25。
  MADRS1/2の固定delay tapsとfeedback/filter演算を含む。
  値を44.1kHzのsample単位と解釈すると約300ms/225ms。
- MIXS4側はstep26から始まり、EFREG4/5へのwriteはstep57/59。
- メモリread/write命令にはADREBによる可変アドレス加算がない。
  少なくとも本microprogramの静的なMIXS1経路は、固定stereo delay＋
  filtered feedback構造と読める。名前だけからchorus/reverbと分類しない。
- MIXS1経路は遅延音だけでなく入力feed-throughも出力へ加える。
  step18/20で入力保持TEMP127を加算し、step23/25の出力へつなぐ。

**含意（推論）**: DSPを全て省略した試聴は、余韻だけでなくeffect send対象音の
相対音量と左右バランスも変え得る。固定gain補正や汎用reverb追加だけで
等価になったとは判断できない。

## 根拠と確認限界

[SEGA SCSP register map](https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p04_14.htm)
でCOEF/MADRS/MPROの配置、[DSP buffer説明](https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p05_10.htm)
でMIXS/TEMP/MEMS/EFREGの役割を確認。microinstruction bitfieldsと
pipeline解釈は[MAME scspdsp.cpp](https://github.com/mamedev/mame/blob/master/src/devices/sound/scspdsp.cpp)
と照合した。これは開発元による参照実装であり、SEGA公式hardware動作の独立測定ではない。

原本EXBの実際のload先・ring base/size・起動時memory値、ゲーム途中のCOEF変更は
未確認。実行されたtransfer function、saturation/rounding、全DSP gainは未測定。
従って上記は静的な構造確認であり、DSP音声の再現成功ではない。
SSF初期化契約は別調査とし、同じ領域を推測で二重実装しない。

## 試聴renderer監査

- forward-loopの最後のfractional sample区間で`np.interp(..., right=0)`が
  loop先頭ではなく0を返す不具合を独立確認。12 loop素材に該当。
  修正担当はrenderer側で、末尾にloop先頭sampleを加えた補間と回帰試験を行う。
- ADPCM loop-entry blockはfilter0であり、実flag付き2周decodeと一度decodeした
  loop領域の繰返しが一致。今回、predictor履歴の再利用自体は差の根拠にならない。
- TLのbit重みは[SEGA volume仕様](https://www.infochunk.com/saturn/segahtml_en/hard/scsp/hon/p04_24.htm)
  と一致。全試験toneのdirect levelは7なのでdirect-level係数は今回の主因でない。
- bend範囲12の固定は一般化上の不具合だが、範囲2のprogram1/2/10は試験曲中
  全noteでbend中央、active bend対象もない。今回の聴感差をそれだけでは説明しない。
- 実ゲームのsequence volume、slot別LFO phase、DSP returnを未取得のまま
  音質が原作と一致したとは報告しない。

## Isolated original-driver reference harness

`tools/ssf_reference_harness.cpp` is authored host code linked to the separately
approved, fixed `ssfplay` object build. It does not modify the emulator, original
assets, or game disc. Input/output paths must be private. It opens one SSF through
the C API, drains eight original command headers, renders an explicit one-second
pre-roll, executes a validated private plan, and captures bounded 44.1-kHz stereo
PCM plus register snapshots. Queue-empty alone is insufficient: initial DSP setup
is deferred. The plan additionally waits for the high byte of RAM `0x8832` to clear.
It writes command parameters before the BE16 header, and each queue/flag wait is
bounded to five seconds. Snapshot timing is host render-block timing, not an exact
68K instruction boundary (the decoder may buffer generated PCM).

Plan format: magic `SRHP`, LE32 version 1, LE32 record count (max 2048); each record
has LE32 kind/address/payload length followed by payload. Kind 1 is a bounded
512-KiB RAM patch; kind 2 is a 16-byte command in the original eight-slot queue;
kind 3 adds a read16 snapshot address; kind 4 waits for a zero word; kind 5 waits
for its high byte to be zero. Kinds 3–5 have no payload. Unknown/truncated/out-of-range
plans are rejected before opening the decoder. Duration is limited to 1–120 s.

Read-only DSP snapshots use the approved core's SCSP address mapping: COEF at
`0x100700`, MADRS at `0x100780`, MPRO at `0x100800`, EFREG at `0x100ec0`.
Slot word 0 snapshots are registers, **not a count of sounding voices**. Driver
status snapshots supplied by the source analysis similarly retain their raw
values rather than labeling every nonzero status an active note.

This reference runs the original sound driver in isolation, not the full Saturn
game or physical hardware. Its source-map loaded flags and omitted SFX banks are
documented in the private image contract. Do not equate it with a verified full
game capture or a PS1 playback result.

### Causal return-mute diagnostic

Harness plan kind 6 is deliberately narrow: no payload, only the sixteen SCSP
return words `0x100016 + 32*i` are accepted, and only EFSDL bits `[7:5]` are cleared
by read/modify/write. Pan and every other register bit are retained; DSP execution
itself continues. Snapshot plans can include a 40-ms first-note observation.

The settled 60-s isolated reference was repeated with this mute applied before the
same start command. Before-start snapshots differed only in six nonzero return
levels: five `E0→00` and one `EF→0F`. All COEF/MADRS/MPRO words remained identical.
The harness checked all sixteen return level fields after each 441-output-frame
quantum: no re-enable was observed during 60 s. This is sampled verification, not
proof of absence of a transient write between host observations.

The aligned output difference RMS was 2419 PCM units (full reference RMS 7085,
muted reference RMS 6245; correlation 0.94185). This establishes a measurable
contribution from effect returns in this isolated reference. It does not establish
that DSP omission explains every perceived difference from the converted preview,
nor does it validate PS1 effect equivalence. Original assets were unchanged.
Private WAVs, snapshots, hashes, and comparison details remain outside Git.

### Reproduction and positive initialization barrier

`tools/ssf_reference_plan.py` now derives private expected COEF/MADRS/MPRO words
from the private source RAM image and contract. Plan kind 7 waits for a read16
address to equal its two-byte BE payload (bounded five seconds per failed check).
All 608 DSP words and six original mixer words must positively match before the
start command. The explicit one-second pre-roll is retained but is **not** the
success criterion. Failure exits before creating the output WAV. Plan files
contain original register values and must not be committed.

From repository root, using the existing approved fixed object build only:

```sh
B=private/toolchain/ssfplay-a28e0d7
c++ -std=c++11 -O2 -Wall -Wextra -Werror \
  -I"$B/niekvlessert-ssfplay_tools-a28e0d7/include" \
  -I"$B/niekvlessert-ssfplay_tools-a28e0d7/src" \
  tools/ssf_reference_harness.cpp \
  $(printf "$B/build/%s.o " $(seq 0 16)) -lz -lm \
  -o "$B/build/ssf_reference_harness"
R="$PWD/private/source_reference"
python tools/ssf_reference_plan.py "$R" "$R/positive_full.bin" --probe
python tools/ssf_reference_plan.py "$R" "$R/positive_dry.bin" --probe --dry
"$B/build/ssf_reference_harness" "$R/mio31_initial_batches.ssf" \
  "$R/positive_full.bin" "$R/positive_full.wav" "$R/positive_full.json" 60
"$B/build/ssf_reference_harness" "$R/mio31_initial_batches.ssf" \
  "$R/positive_dry.bin" "$R/positive_dry.wav" "$R/positive_dry.json" 60
python tools/ssf_reference_compare.py "$R" "$R/positive_comparison.json" \
  --full positive_full --dry positive_dry
```

The comparison script verifies identical pre-roll, equal-format/length PCM,
exactly the six intended before-start register changes, preserved non-EFSDL bits,
and zero sampled mute re-enable observations. It writes hashes and aligned PCM
metrics. `--probe` includes all 32 slot register tuples and source driver slot
fields; snapshots cover each 10 ms of the first 200 ms, then once per second.
These are read-only snapshots, not added game logic or an audio transformation.

The approved fixed external source tree is identified by
`tools/ssf_reference_source_manifest.json` (139 public Git blob hashes). The
authored build script checks all listed source blobs immediately before compiling
and requires Linux LP64. Reusing the existing approved object build above does not
download or alter third-party source.


### Native-reference envelope fidelity

`tools/ss_reference_envelope.py` is a small authored trial-only EG model, with
eight synthetic tests in `tools/test_ss_reference_envelope.py`. It implements
only the currently used D1R=DL=HOLD=LPSLNK=0 topology. It is not a full SCSP
emulator and is not evidence about physical hardware accuracy.

Evidence in the approved pinned source `mednafen/src/ss/scsp.inc`:
- Lines 1006–1065: attenuation-state attack recurrence, global-clock gating,
  decay/release updates and phase transitions.
- Lines 1470–1503: key scaling clamps KRS + signed octave to 0..15; negative
  octaves do not reduce rate below the raw rate. Initial attenuation is 640
  unless AR + key scale reaches the immediate-attack threshold 32.
- Lines 1641–1659: envelope, TL*4 and ALFO share one attenuation domain; output
  uses a piecewise integer gain rather than independent exponential gains.
- Lines 328–347: pan attenuation alternates shifts and a 3/4 multiplier.
- Lines 1623–1629: sample interpolation uses 6 fractional bits. The host's
  floating-point interpolation is higher precision, not bit-identical.

The previous host audition began noninstant attacks at amplitude 383/1023
(0.3744). This core begins at attenuation 640, gain 127/131072 (0.000969), and
reduces attenuation exponentially. There are 622 trial notes using AR16/20/25.
The old rate-index law can also turn program7 D2R2 with negative octave into an
indefinite hold, whereas the approved core continues decay. Pan5 uses 0.1875 in
the core versus 0.1778 in the exponential host approximation; this is a smaller,
but concrete, level difference. These are reference-model differences, not
claims that every audible discrepancy has been explained.

A single isolated synthetic constant-loop probe (`tools/ssf_envelope_probe.cpp`)
uses actual program6 event400 EG/pitch registers (AR16/D2R6/RR18/KRS0,
pitch0x68c1), but no original waveform/driver, DSP or LFO. Against its first3000
output samples, the new model has RMSE 0.118 PCM units with zero latency offset;
the previous host formula has RMSE 3205. Native first samples are13, and peak13716
occurs at sample2096. The core's final 27/32 scaling is included in the comparison.
This validates this representative attack curve only; no full musical fidelity
or PS1 playback approval follows. Key-off is injected at a buffered host boundary,
so it is not used as a precise release-timing measurement.

Optional final harness argument exports built-in sample-stamped register-write
CSV. Capture begins immediately after opening (before initialization/pre-roll),
not after setup, because that API resets the core. A five-second run produced PCM
identical to the first five seconds of the uncaptured reference. RAM-write events
are not exported. Timing analysis must retain the pre-roll and decoder buffering.

`release_bound_frames(env, pitch)` supplies a cached conservative finite tail bound
from the maximum EG clock spacing and minimum positive release increment, through
attenuation1023. Zero RR refuses a finite bound. Tests cover all current trial RR
codes from zero attenuation at an offset global clock phase. This avoids truncating
new-model tails using the older model's release times.
