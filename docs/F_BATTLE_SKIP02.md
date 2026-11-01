# BATTLE_SKIP02_TRIAL01

**後続：本人は顔と冒頭の改善を確認したが、再生中のテンポ低下を報告。適用範囲を修正した[BATTLE_SKIP03](F_BATTLE_SKIP03.md)を配布。以下は02時点の有限確認記録。**

2026-11-01。[Drive配布フォルダー](https://drive.google.com/drive/folders/1vzx6RK1c7WE_yE_h84B9dSVuygOFiuLR)。BATTLE_SKIP01へ、**会話の顔再利用時の欠落対策**と**場面切替時のBGM譜面の早送り対策**を統合した試験版。受入済み54曲の素材と□戦闘スキップは維持。No.55〜60はPS版のまま。場面切替の待機全体を解決した版ではない。

`.zip.001`〜`.004` を同じフォルダーに置き、ZArchiver等で `.001` から展開する。通常DuckStation、8MiB RAM、CPU100%。旧ステートは実行コードを旧版へ戻すので、新CHDを通常起動し、ゲーム内のメモリーカードセーブから再開する。[ファイル・Drive識別情報](../manifests/battle-skip02-trial01-drive.json)。

## 変更点

- 同じ表示済みの顔を再利用する会話要求では、共有読込bufferをもう一度画像として展開せず、既存の顔spriteとVRAMを保持する。新しい顔の読込は元の経路。[本人の2ステートによる原因と修正確認](F_PORTRAIT_20261101.md)。
- 長いMAIN処理停止中に蓄積したtickを新曲へ適用しない。4回以下の通常の処理揺れは消化し、4回を超えた履歴は物理時計だけ進め、譜面をまとめて早送りしない。同一遷移では新曲の約1秒後の進行が2.933秒から1.000秒へ変わった。[固定比較と制約](F_TRANSITIONS_20261101.md)。

媒体ソースは `613f285646b4ebf9d949c30ce097462590fb777a`。core SHA256は `562b05eeb65beee35ab9e2570d07a8f93f9b594a78dbc27aafbaf49d0957a15d`。accepted BGM coreの元領域の変更はカード待機対策と時間管理の計8byte、顔対策は原プログラムへの3命令／pointer。native hook計51、wrapper 3724/4096byte。曲データの再変換はない。

## 今回確認したこと

実行記録は[manifest](../manifests/battle-skip02-runtime-20261101.json)。コード範囲と全宣言hookを媒体と保存RAMで照合した。

|確認|結果・境界|
|---|---|
|生成CUEを通常起動→直接コンティニュー|ゲーム内メモリーカード読込後、マップ復帰。record38 bound1、BGM fault0、bank pending0/fault0、tick pending0|
|配布CHDを別途通常起動→サウンドテスト|No.1→2→3→4、停止→4再開。各曲の観測点でbound1、BGM fault0、bank pending0/fault0。原解放の完了数は2→3→4→5→6と進行|
|上記切替の録音|122.841秒、44100Hz stereo。PCMクリップ0、最大振幅−0.099dBFS。停止に対応する無音と再開を確認。混合音声の統計であり、全ての停止異音が消えているとの聴感判定ではない|
|顔と□攻撃|前回の統合候補とcoreが同一。本人の直前ステートのコピーで顔保持、続く8要求、別の最終確認コピーで計算・確定各1回、表示fault0。今回cold bootで同じ会話まで到達したという意味ではない|
|配布ファイル|CHDのraw/overall SHA1検証、再展開BINと生成媒体のSHA256一致、4分割ZIPからのCHD SHA256一致。Drive上6ファイルの名前・サイズ・親folder一致。connectorはリモートchecksumを返さなかった|

Android実機での展開・操作、長時間、全会話形式・表情・全戦闘の確認は未完了。

## デモ経由のbank待ち：今回絞った観測

前版の「native bank1 active0なのにpending1/failed1が残る」保存状態は未解決。初期化・Open・Open callback・Closeの4入口だけに有限traceを置く診断を追加した。64呼出しで記録を打ち切り、取りこぼしと未完了を出力する。元の戻り値を変更せず、trace codeとhookを保存RAMで照合する。ゲーム素材やメモリpayloadを公開しない。

今回の候補CHDから保存した冒頭状態へtraceを組み込み、ゲッターのデモへ進み、Startでタイトルへ戻った1例は11呼出し、取りこぼし0、bank pending0/fault0で終了した。記録範囲ではglobal initなし、Open callbackの失敗なし。保留中のCloseは後続の通常処理で完了しており、この成功例を既知の失敗原因の証明には使わない。初期化本体の入口は `800fe658`（`800fe638` は別の小関数）。

**次は既存の失敗経路を、この4入口の前後とresident側のClose呼出元へ対応付ける。** active0だけを根拠に保留を消したり、SPU領域を再解放したりする変更はしていない。今回成功したデモ終了を、未解決例の解消へ拡張しない。当面はタイトルから直接コンティニューする。

## 再生成と追跡手順

識別済み私有媒体・core・元素材と、[顔欠落manifest](../manifests/portrait-reuse-20261101.json)の入力が必要。

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/skip" --display --fresh-ticks --portrait-reuse --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$FRESH_PRIVATE/skip" --out "$FRESH_PRIVATE/media" --write-media
chdman createcd -i "$FRESH_PRIVATE/media/SRWF_F_SKIP_DIAGNOSTIC.cue" \
  -o "$FRESH_PRIVATE/SRWF_F_SS_BATTLE_SKIP02_TRIAL01.chd" -np 2
chdman verify -i "$FRESH_PRIVATE/SRWF_F_SS_BATTLE_SKIP02_TRIAL01.chd"
# 再展開BINのSHA256照合後、7z a -tzip -mx=0 -v90m で4分割し、展開CHDを照合。

# 別の診断コピー。配布媒体にはこのtraceを含めない。
python tools/probe_f_bank_lifecycle.py --workspace "$RESTORED_WORKSPACE" \
  --state "$PRE_DEMO_STATE" --out "$FRESH_PRIVATE/bank-trace" \
  --core "$MEDIA/FCORE.bound.BIN" --media-build "$MEDIA/build.json" \
  --music-build "$STAGE22_CORE/build.json"
# 通常DuckStationでinput.savから指定のデモ終了操作を行い、保存する。
python tools/inspect_f_bank_lifecycle.py --state "$CAPTURE" --probe "$FRESH_PRIVATE/bank-trace" \
  --core "$MEDIA/FCORE.bound.BIN" --media-build "$MEDIA/build.json" \
  --music-build "$STAGE22_CORE/build.json"
```

traceはスタックと実行時間を変えるため原版の速度対照にはしない。今回の冒頭入力と出力のhash、trace source/image識別情報、全11行はruntime manifestに保存した。
