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
