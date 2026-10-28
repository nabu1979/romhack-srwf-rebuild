# Source tempo state: isolated host fixture

2026-10-28。`tools/source_tempo_state.py`は原作の通常モードにおける独立tempo状態遷移だけのfixture。production、既存v1 score、Colab、音声出力を変更しない。

## 一次根拠と静的事実

私有入力`SDDRVS.TSK` SHA-256:
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`

既存自作`tools/ss_analysis_m68k_static.py`で確認した**ファイルoffset**。逆アセンブラは未知命令を残すため、以下は確認できた分岐・命令範囲に限る。

|offset|確認事実|
|---|---|
|0x5622–5646|tempo終端=header+word(+4)、loop先=header+word(+6)。+6が0ならloopなし。初回読出しはheader+8。|
|0x564a–5678|currentと終端を比較し、終端なら独立tempo loop pointerへ戻る。duration32、tempo32を読み、currentを8byte進める。|
|0x497c–4984|旧incrementをtempo残Q8から減算。borrowがなければ次segmentを読まない。残がちょうど0でもその呼出しでは遷移しない。|
|0x49c6–49cc|次durationを保存し、duration<<8を残Q8へMOVEする。負の超過分を次segmentへ足さない。|
|0x4a34–4a50|通常モードのtempo値とincrement更新。increment=floor(512000/floor(tempo/ppqn))。|
|0x4a70以降|同一呼出しのnote側処理はtempo更新後。更新があれば新incrementを使う。|
|0x4b18|note残Q8はdeltaのADD。tempo残Q8のMOVEとは異なる。|
|0x5546–5564|note loopはnote pointer側だけを戻す。独立tempo pointerをresetしない。|
|0x4c58–4c92|起動時の先頭tempo duration、値、Q8残、通常incrementを設定。最初の有効更新呼出しとの位相は本fixtureでは決めない。|

## APIと境界

`TempoState(segments, ppqn=..., loop_index=..., current_index=..., remaining_q8=...)`に観測または明示的に選んだsnapshotを渡す。`remaining_q8`に暗黙の初期値はない。各`step()`は**有効なtempo更新経路への1回の進入**であり、タイマー割込みが必ずこの経路を通るとの主張ではない。

- duration0でも同じstep内で後続segmentを連続消費しない。次の有効呼出しでborrowし次へ進む。
- 旧incrementで残時間を減算し、更新後のincrementをnote側用として結果へ返す。
- note loopのreset APIは設けない。note側の境界発生はtempo状態変更の理由にしない。
- duration<<8の32bit overflowは未検証ケースとして拒否する。値を丸めて受容しない。
- ppqn24–960、tempo200000–1500000とDIVU制約を検証。
- tempo override/速度調整(+0x21/+0x36)、非loop終端、active/paused gating、起動コマンド遅延、voice寿命、wall-clock換算は範囲外。
- sourceが非loopで曲を終えてもtempo表自体にはloop先があり得る。音楽全体の終了判定を本fixtureに委ねない。

## データ上の照合と推論

原作BGM.BIN SHA-256:
`97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131`

65recordともtempo loop先あり、41recordは全segment同tempo。duration0のsegmentは2個。record26の名目tempo intro/周期は7675/84480tick、record31は11520/46075tickで、それぞれnote境界と名目上は一致する。一方、note非loopのrecord46/48/56/61にもtempo loop先がある。

**推論:** 名目tick境界の一致からtempoをnote loopごとに再初期化してよいとは言えない。独立pointer、残Q8、更新順を維持する必要がある。全曲の実機loop位相を検証したという意味ではない。

## テスト

`PYTHONPATH=tools python -m unittest test_source_tempo_state -v`

strict borrow、残0境界、duration0、残差discard、新旧increment順、独立pointer wrap、note loop非干渉、整数除算順、明示snapshotと範囲拒否を検証。これは小さな状態モデルの検証であり、原作全schedulerの再現・演奏品質・統合成立の判定ではない。

## C connection component

`driver/srwf_source_tempo.c/.h` provides the same isolated normal-mode transition
with a caller-owned immutable segment table and explicit snapshot. Invalid input
leaves state/output unchanged. It has no playback, note-loop or hardware API.
`tools/test_source_tempo.c` passes strict host compilation and sanitizer checks;
the existing Zig toolchain also compiles it for MIPS-I. No production link is
changed. Reproducible asset-free differential verification:

```
python tools/verify_source_tempo_c.py
```

Four explicit initial states, 40,000 eligible calls total, match Python in every
result field. This is a deterministic component check, not clock or game
execution validation.
