# BATTLE_SKIP01の場面切替：冒頭早送り・待機・顔欠落

**後続：4 ticket超を再生中にも保留する02の方式でテンポ低下を確認。03は成功Play後の最初の1回だけ持越しを除く。[比較・修正・待機時間の残件](F_BATTLE_SKIP03.md)。以下のdeadline4は旧方式の調査記録。**

2026-11-01。本人が対象を `BATTLE_SKIP01_TRIAL01` と確認。報告は、インターミッションで顔グラフィックが欠ける場合がある、新場面で曲の冒頭が切れ数秒進んだ状態から聞こえる、場面切替が原版より長い場合がある、の3点。

**冒頭早送りの原因を一つ特定し、修正候補を実装した。後続では[本人の2ステートから顔欠落を再現し、別の修正候補も実装](F_PORTRAIT_20261101.md)。全遷移の待機は未解決。後続の[BATTLE_SKIP02](F_BATTLE_SKIP02.md)へ両対策を統合して配布。** [clockの実行・ソース識別manifest](../manifests/transition-clock-20261101.json)。以下のclock比較は前回の固定記録。

## 古いtickが新曲へ持ち越される

stage22のIRQは毎tick `srwf_main_ticks.posted` を増やす。MAINはBGM pumpの前後に最大4件ずつ消化する。長い読込み等でMAINが止まってもticketは増え、新しい曲をbindした際も曲世代の境界がない。新曲の譜面と音量ランプが古いticketを消化してしまう構造だった。

配布版の保存状態にはpending309、別の時点にはpeak440（60Hz換算約7.3秒）がある。ただしpeakだけでは新曲への影響を証明しないため、同じ遷移途中の状態に有限のread-only traceを追加し、record変更・posted/taken・source steps・VSyncを記録した。

record49→38で、新曲が最初に観測された時点に**117 ticket**が残っていた。その後61 VSyncでsource1470 step＝約2.933秒分が進行した。新曲には開始前の約1.95秒分の処理待ちまで適用され、最大8 callbackを同じVSyncに消化していた。音声を録音して全音の欠落を確認した結果ではないが、譜面の早送りは実行記録で確認できる。

## 修正候補と対照

`fresh_ticks.c` は、既存の一回の処理枠に合わせて4 ticket以下の遅れを通常消化する。4を超える遅れでは過去のticketを現在の譜面へ追いつかせず、物理clockだけ経過分進め、現在のcallbackを1回行う。譜面イベント自体は削除せず、長い処理停止中は譜面が待つ方針。SPUの既存envelopeは物理時間で動き続ける。

|同じ保存点からの計測付きrun|新曲最初のpending|約1秒後の譜面進行|2秒後の譜面進行|保存点から新曲処理開始まで|
|---|---:|---:|---:|---:|
|現行処理|117|2.933秒（61 VSync）|3.935秒|1365 VSync ≒22.75秒|
|全ての遅れをまとめる初期案|1|0.966秒|1.900秒|507 VSync ≒8.45秒|
|4以下の遅れは維持する候補|1|1.000秒|1.999秒|763 VSync ≒12.72秒|

全てをまとめる案は、通常の小さな実行揺れも捨ててテンポが遅れるため不採用。候補は通常の揺れを維持し、数秒分の早送りを除去した。上表はinstrumentation付きのVSyncによる有限比較。原PS版との同場面の総ロード時間比較でも、無計測版のwall-clock保証でもない。

`--fresh-ticks` で明示的に有効化する。既定の配布版再生成には入らない。カード対策の1命令に加え、`80211bdc` の `srmt_take` 呼出し1命令を差し替える。accepted BGM core内の変更は合計8byte。曲素材・原戦闘計算・画像ファイルは変更しない。

統合候補を同じ遷移状態で実行し、record38 bound1／BGM fault0、bank pending0／fault0、待ち行列0を確認した。別の最終確認状態から□攻撃を実行し、受付・省略・計算・確定各1回、表示fault0、BGM record14 bound1／fault0で復帰した。全コード範囲・hookを新coreと照合済み。これらはステートコピーへの組込み試験で、候補CHDのcold boot確認ではない。

MAIN側の音量ランプも同じcallback内にあるため、大きな遅れを捨てる区間ではその履歴も再生しない。通常のフェード・停止異音・長時間を含む回帰確認と音声確認が必要であり、本人が受け入れた音質を維持した完成版とはしていない。

## 顔欠落・その他の待機

`FACE.BIN` は原PS版と配布版で同じLBA12451・362647byte、SHA256 `44d1aa64a9e6bef0bf812ca5892e76eee599c0ac3cb41229f10d2177bed7e902`。媒体上の顔素材の欠落／改変は確認されない。本人の直前／欠落ステートを受領し、後続調査で顔textureとCLUTも保持される一方、描画サイズが0×0になる経路を確認した。[再利用時の誤った再展開と修正候補](F_PORTRAIT_20261101.md)。この2状態は□未使用で、bank待ちも0だった。

前回デモ経由で検出したBGM未復帰は、別にbank1がpending1／failed1／attempted0のまま、原側activeフラグ0になっている。保存したSPUアドレス・header pointerは現在値と同じ。解放待ちを無条件に消すと所有権を誤るため、そのような修正はしない。原Closeへの7 callsiteはいずれも既存hook対象。原ライブラリには初期化とOpen失敗時にもactiveフラグを消す経路があり、次にそのどれが実行されたかを追う。これを今回の顔欠落と同一原因とは断定しない。

## 再現

入力はmanifestでhash固定された私有ステート。原音・媒体・ステート・画像は公開しない。

```sh
# 現行処理のtrace。deadline候補は --legacy-predicate を外し --max-debt 4。
python tools/probe_f_transition_ticks.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-cold05-loaded.private.sav" \
  --out "$FRESH_PRIVATE/control" --legacy-predicate
# 通常DuckStation（8MiB・CPU100%）でinput.savを診断用媒体上に読み、遷移を進めて保存。
python tools/analyze_f_transition_ticks.py --probe "$FRESH_PRIVATE/control" --state "$CAPTURE" --record 38

# 新しい統合候補。write-mediaなしなら小さなcore/loader検証packageのみ。
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/skip" --display --fresh-ticks --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$FRESH_PRIVATE/skip" --out "$FRESH_PRIVATE/package"
python tools/inspect_f_transition_state.py --state "$CAPTURE" \
  --core "$FRESH_PRIVATE/package/FCORE.bound.BIN" \
  --media-build "$FRESH_PRIVATE/package/build.json" --music-build "$STAGE22_CORE/build.json"
```

公開probe builderでcontrol／deadline4のimageと入力ステートが実測用のものにbyte一致した。C/UBSanでは117 ticket持越し、通常1〜4 ticketの揺れ、32bit wrap、従来モードを検査。既存skipのC/UBSanとPython契約3検査も通過。候補への統合と、顔欠落の修正・全場面の完成を区別する。
