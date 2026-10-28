# Passive layer-clock pending-window census

2026-10-28。全曲接続前に、**現実のlayer_clock C**をhostで実行し、音声/native APIを一切呼ばずcallback時刻を記録した。結果は「どの曲でもそのまま60Hz tailへ接続できる」ではない。

## 結果と接続判断

65record初巡traceを全件完走し、終端後のgateもdrain。無発音source note 8件もsource順とtimer占有を保持して再実行し、以下の衝突数は変わらなかった。これは初巡を切ったhost診断であり実機/定常loop全gate完走の主張ではない。139,130 expanded layer on/offを処理。仮定60Hz commit窓で**32record・909layer**のon/offが同窓になった。

- record31（既存Mio試験）: 4 / 1,712。従来短音4件との整合はあるが、旧productionの出音を再測定したものではない。
- record26（多層代表）: 0 / 3,133。
- record1: 271、record13: 79、record14: 329。同問題が代表曲だけの軽微な例外とは扱えない。

同じsource-clock traceに仮想commit頻度を変えた比較:

|仮想commit Hz|同窓on/off layers|該当record数|
|---|---:|---:|
|60|909|32|
|120|225|15|
|240|24|9|
|1000|0|0|

**実用判断:** 全曲adapterを60Hz tailで8/9 source stepsずつ直接発音させる構成は、原作noteを保つ基準では未成立。120/240Hzでも本条件では相殺候補が残る。1000Hzは本traceの同窓衝突をなくす比較条件であり、PS1 IRQの安全性や採用推奨を示さない。

## 実装と再現

- `tools/layer_pending_window_probe.c`: native callbackなしのreal `slc_step` host harness。
- `tools/verify_layer_pending_windows.py`: private原本から時間/層構造だけの一時v2 streamを作成し、host compileと65record実行。新規ソフト導入なし。
- `manifests/layer-pending-windows.json`: metricsのみ。原本hashと検証コードhashを記録。

```sh
PYTHONPATH=tools python tools/verify_layer_pending_windows.py
```

原作プログラム/PCMへの参照を再生しないため、program/sample/pitch/regionは中立placeholder。notesのtick、duration、key/channel/velocity、同note layer groupは保持する。controlsは時間情報がnotesの絶対tickへ既に含まれるため発音窓の計数には入れない。音色・controller効果の適合性は本試験の対象外。

## 明示した条件と限界

- source eligible callを88/44100秒、tailを厳密60Hzとした**仮想rational phase0**。実ゲームのtail時刻・busy bypassではない。
- snapshotはfirst tempo duration<<8、first note tick<<8。startup phaseを実測したとはしない。
- sourceのloopを初巡終端で切った診断streamとして扱い、既発行gateをdrain。定常loop carry全体の検証ではない。
- grouped source gateを使う。hardware voice allocator、SE/voice競合、sample早期終了、source queue遅延はモデル化しない。
- on/off同窓は、既存owned releaseが未Flush KONを消す条件に該当し得る**出音欠落リスク**であり、各909layerを実機で聴いて無音確認したとの意味ではない。
- rate比較は同じ仮想phaseであり、全phaseの最大/最小保証ではない。60Hzで0だったrecordについても全面適合判定には使わない。

## 原作保持基準での対策比較

### 別timer/高頻度commit

sourceの発行間隔を細かく保てる可能性はある。ただし実証されたnative入口は通常tailだけ。追加IRQ資源、優先度、全native callerとの直列化、最悪処理時間、pending shadowの競合をまだ検証していない。全体SsSetTickMode変更やextra global Flushは他SE/voiceにも影響するため実装・有効化しない。

### 保持event queueを60Hzで消費

同窓のon/offを捨てず保持すれば、欠落を最低1commit窓の音に置き換えられる。しかし約16.7ms単位へgateを伸ばす/後ろへずらすことになり、duration、同時発音、混雑時遅延が変わる。単なるbuffer追加では原作時刻を復元できない。原作忠実性を優先するなら無条件採用できない品質tradeoffである。

### 現段階の安全な進め方

既存accepted productionは維持。native APIを呼ばない本traceで問題を可視化し、次は実tail cadence/IRQ coverageを取得する。原作イベント時刻を保つcommit経路の根拠が揃う前に、保持queueの遅延や短音伸長を既定仕様へしない。foreign SE/voiceを守る現lease/epoch/own-bit制約は外さない。
