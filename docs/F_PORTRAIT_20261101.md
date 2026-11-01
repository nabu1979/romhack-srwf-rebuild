# BATTLE_SKIP01：会話中の顔が白くなる経路と修正候補

2026-11-01。本人の「1が直前、2が非表示」の2ステートを照合し、**1から会話を2回送るだけで上段の顔欠落を再現した。再利用時の不正な再展開を防ぐ候補を実装し、同じ位置で顔が残ることを確認した。** 後続の[BATTLE_SKIP02](F_BATTLE_SKIP02.md)でこの候補を配布。以下の顔確認はステートコピーによる固定試験。識別情報と数値は[manifest](../manifests/portrait-reuse-20261101.json)。

## 保存された状態で確認できること

入力はDuckStation version82、8MiB。residentの全コード範囲と配布版hookを照合し、`BATTLE_SKIP01_TRIAL01` に一致。戦闘スキップの受付・計算・確定はいずれも0で、この2状態ではスキップ表示は動いていない。BGMはSS record53、bound1、fault0、bank解放待ち0。今回の顔欠落を、既知のデモ経由再開時のbank待ちと同一視しない。

正常時は上段にさやか。非表示時は上段の顔枠が白く、下段の甲児は表示される。上段の2枚分の描画packet `801496f8 / 8014970c` は、幅・高さが双方 **40×40 → 0×0**。一方、上段の顔texture（VRAM x464〜473、y376〜415）とCLUT（x0〜15、y491）は両状態でbyte一致する。顔そのものが消えたのではなく、描画サイズが壊れている。

`FACE.BIN` の原版／配布版一致は[前回記録](F_TRANSITIONS_20261101.md)のとおり。今回の読込みslotも完了扱いで、CD残セクタ0、retry0。元EXEの `80053000..8010ef00` を比較し、宣言済みhook以外の命令差分も0だった。

## 要求から失敗までの実行記録

場面を探し回らず、同じ直前状態のコピーに有限のtraceを置いた。通常DuckStation、8MiB、CPU100%、Software renderer。計測はstack配置と実行時間を変えるため、無計測の再現と区別する。

1. 甲児への切替は、原要求 `80073150(mode=2, window=0, record=85)`。FACE record85の1538byteを読み、原 `80071de0` の画像展開は成功し40×40を返す。
2. さやかへ戻る要求は `mode=2, window=1, record=0`。原呼出元 `800d2c58..800d2ca0` は、同じ顔ID・表情ならrecord0を渡す。既に開いているwindowでは新しいFACE読込みを行わない。
3. しかし、後続の原handler `8006a090` はその区別をせず、表示済み顔の数を消して `8006d020` を呼ぶ。そこから共有作業領域 `801c0000` を顔画像として展開する。
4. この時点の作業領域は画像headerではない。`80071de0` は2回とも `-1`。呼出側は失敗を成功相当へ落とし、展開処理が設定していないstack上の幅・高さをpacketへコピーする。本人の状態と無計測の再現では0×0になった。計測付きでは別の未初期化値になることがあり、それを画像本来の寸法とは扱わない。

**保持すべきなのは表示済みの顔であり、共有読込みbufferの内容ではない。** bufferが他用途へ変わったことだけをCD転送破損とは呼ばない。その内容を書いた全経路の特定は今回の証拠に含まれない。

比較として、MAINの譜面処理だけを止めたコピー、さらに8MiB設定を除く配布hookを原命令へ戻したコピーでも、record0→不正header→展開失敗は残った。後者ではcustom tick/source_stepsが入力時から進まないことも確認した。したがって、この保存状態からの失敗を「BGMのCPU負荷だけで発生」とは説明できない。ただし、改変なしの原PS版をcold bootして同場面まで進めた比較ではなく、**原版固有のバグなのか、保存点より前の変更が到達条件を作ったのかは未確定**。

## 修正の範囲

[`f_portrait.c`](../driver/skip/f_portrait.c) は、原要求routineの入口で全要求を観測する。`mode=2 / window<2 / record=0 / 既に表示中` のときだけ、一回限りの再利用記録を残す。後続handlerで同じwindowが処理対象、新規読込みフラグなし、と確認できた場合、表示済みspritesとVRAMを保持し、原のテキスト表示処理へ進む。

新しい顔、閉じたwindowへのrecord0、`0xffff`、別window、次の要求では適用しない。次の要求は必ず以前の記録を破棄する。固定40×40の書込み、画像の差替え、失敗を成功にする再読込みは行わない。

`--portrait-reuse` はopt-in。原要求入口2命令と後続handlerのtable pointer1個を置換し、最初の2命令をtrampolineで実行する。元GP、5引数、戻り値、native stack ABIを維持する。loaderは51 hook、3724/4096byteに収まり、素材54曲は維持する。今回の統合候補には前回の `--fresh-ticks` も入っている。

## 確認結果と残件

- 同じ直前状態→同じ2回の会話送りで、上段さやか・下段甲児が正常表示。顔texture／CLUTは正常な入力と同じhash。新規要求1回は原経路、再利用1回は保持経路。
- 続く会話まで計8要求、原経路2回・保持6回。windowが閉じる会話を経ても甲児の表示と台詞が進行。BGM record53 bound1／fault0、trial fault0。
- 別の自軍移動後の最終確認から□戦闘を実行。受付・省略・計算・確定各1回、結果表示phase7、176 tick、表示fault0、BGM record14 bound1／fault0。
- 実行後の候補residentコード、全51 native hook、resident call gateを照合。C/UBSanで再利用・新規・閉じたwindow・sentinel・要求入替え・記録の一回消費を検査。既存skip／fresh-tickのC/UBSan、Python契約3検査も通過。新optionを付けないbuildでは、component・combined core・wrapperが配布済みBATTLE_SKIP01とbyte一致した。

**後続のBATTLE_SKIP02で通常起動と有限の曲切替・停止録音を確認。未完了：Androidでの本人確認、別の会話形式・新表情・長時間、全ての停止異音の聴感判定。** 場面切替の全待機時間、デモ経由再開のbank待ちは別の残件。顔欠落の修正確認を、3症状全部の解決へ拡張しない。

## 再現手順

原媒体・ステート・画像・RAM dumpは非公開。公開inspectorの出力は寸法、状態値、hash、要求引数に限り、顔画像や会話本文を含まない。

```sh
# 原状態の読み取り。コード照合は inspect_f_transition_state.py を併用。
python tools/inspect_f_portrait_state.py --state "$PRIVATE/SRWFMODEXE_1.sav"
python tools/inspect_f_portrait_state.py --state "$PRIVATE/SRWFMODEXE_2.sav"

# 特定済みの直前状態への有限trace。input.savを通常DuckStationで読込み、
# ○を離して押す操作を2回（各操作後に台詞を待つ）、その後保存。
python tools/probe_f_portrait.py --workspace "$RESTORED_WORKSPACE" \
  --state "$PRIVATE/SRWFMODEXE_1.sav" --out "$PRIVATE/portrait-trace"
python tools/inspect_f_portrait_state.py --state "$PRIVATE/trace-result.sav" \
  --probe "$PRIVATE/portrait-trace/build.json"

# 基準の最終確認状態から候補をbuild。媒体はまだ作らない。
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$PRIVATE/portrait-skip" --display --fresh-ticks --portrait-reuse --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$PRIVATE/portrait-skip" --out "$PRIVATE/portrait-package"
python tools/prepare_f_portrait_candidate.py --state "$PRIVATE/SRWFMODEXE_1.sav" \
  --from-package "$BATTLE_SKIP01_PACKAGE" --to-package "$PRIVATE/portrait-package" \
  --music-build "$STAGE22_CORE/build.json" --out "$PRIVATE/portrait-input.sav"
```

`prepare_f_portrait_candidate.py` はhashを固定した直前状態のみを対象とし、BGMの実行中データを保持してidleのskip componentと宣言済みhookを入れ替える。公開手順で試験に用いたcandidate input.savをbyte一致で再生成した。旧ステートを新CHDへ読み込むだけではresidentが旧版へ戻るため、媒体試験の代わりにはならない。後続の配布はBATTLE_SKIP02のDrive上4分割ZIP。
