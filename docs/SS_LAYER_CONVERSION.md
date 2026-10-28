# SS音色多層解決と可変変換の現在地

確認日2026-10-28。原本の技術的意味の検証であり、曲名対応・置換範囲・品質トレードオフの決定ではない。原本、音源、媒体は同梱しない。配布中のv006/v007およびColabは変更していない。

## 原作driverの規則

対象 `SDDRVS.TSK` SHA256 `59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`。以下は原本命令の静的追跡であり、SS CPUを実行した検証とは区別する。

- program処理 `0x1a28..1a6e` は範囲検証後の `0x1a4c` だけで設定を書換え、範囲外は直前値を保持する。489音に影響する5命令を、未定義音色に置き換えない。
- note処理 `0x31b6..31d8` は鍵域一致regionを全収集し、`0x342a..3440`で各layerを発音する。PCMが共通でも音程・包絡・panの異なるregionは別識別子を保持する。鍵域なしは `0x3816` の診断だけで新規発音しない。
- CC32はbank選択。今回の65件は全て0。CC0/5/6/98/99のdispatchは `0x2c5c` の診断設定のみ。旧走査が非zero bank候補としたCC0はbank変更ではなかった。raw制御列は監査用に保持するが、そのままPSへ実行できるとは扱わない。
- FM判定は最初に選ばれたregionの `+0x19` bit7（`0x322e`）。今回の有効発音には該当なし。
- sequence opcode0x82は `0x542e` table値から `0x5546..5566` へdispatch。時刻加算と保存sequence pointerへの移動だけで、program/bank/controllerを初期化しない。曲開始時のpointer clear `0x5616` は別処理。よって初巡と定常巡で音色解決が異なる場合がある。

## 実装・回帰結果

[planner](../tools/ss_layer_plan.py)はregionごとの識別子と共有PCM識別子を分離し、重なる鍵域を別laneへ分ける。native一回のKeyOnが複数voiceを返す前提を現owner adapterへ持ち込まないための計画であり、まだruntimeへ接続していない。9件の合成試験、全65件のsource計画を通過。必要native programは初巡最大37、これだけでVAB/voice/SPU資源が足りる証明ではない。

[実変換検証](../tools/verify_layer_conversion.py)／[結果](../manifests/layer-conversion-regression.json)：
- 指定曲record31：1712音の共通note全field、制御列、compact score、instrument/sample metadataが不変。PCM/ADPCM103536Bは現v007 battle archiveのVBとも完全一致。
- 多層代表record26：2733原音符のうち403を2層展開し、原作で鍵域なしの3音を新規発音しない規則により3133 layer音符。21region・21sample・21native program、ADPCM96016B。前進loop反復時のdecoder履歴一致と単発終端を実変換で検証。曲名は未同定。
- 実変換は新しいprivate出力に限定する。[converter](../tools/ss_convert_layers.py)は未対応loop・容量超過・音程範囲外で停止し、勝手なclampや音色脱落をしない。

[loop carry検証](../tools/verify_layer_loop_carry.py)／[結果](../manifests/layer-loop-carry.json)：program状態を保持するとrecord19/22/37/42/55/58の470原音符で初巡と定常巡のregion/program対応が変わる。定常巡から次巡のprogram計画は固定点一致。指定曲31にはこの差はない。これはprogram/regionだけの検証であり、controller/tempo/演奏中voiceのcarryやゲーム内継続再生は未実装。

## 次に閉じる境界

1. 原作状態保持を維持した可変score/table/runtime接続。初巡の解決結果を全巡回に複写しない。
2. record61の実使用pingpong60 layer発音と、record8のstart=end=0のSCSP動作。旧「今回一周で使用なし」は曖昧regionを落とした走査によるものだった。
3. record7のSPU pitch範囲外。音程を変えない解決を検証し、品質トレードオフが必要なら本人へ確認する。
4. SPUのSE/voice/reverb予約、native優先度、releaseを含むvoice需要、曲切替。nominal gate重複最大30を実測同時発音数と混同しない。

効果の小さい4短音修正は本人方針で見送りを維持。新たな試聴は細かく要求せず、意味ある変更群と必要な実ゲーム確認をまとめる。未決要件は推測で埋めない。

可変regionの[輸送形式・VAB staging検証](LAYER_TRANSPORT.md)を追加。既存runtimeとの接続は未完了。
