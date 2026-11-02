# Fの追加6項目：対応曲と使用箇所の調査（2026-11-02）

後続の更新：旧No.60のSS対応先は通常BGMではなく音声ID0x7f00と判明し、[MUSIC57_TRIAL01](F_TITLE_FANFARE_20261102.md)へ追加。以下の未確定記述はMUSIC56時点の調査履歴。

対象はBATTLE_SKIP06の54変換／6原版から残ったNo.55〜60。本人の指示により、今回の主作業はFの残曲。戦闘スキップの例外や回帰監視を新たな主作業へ広げず、F完結編は別ゲームとして対象外とする。

## 対応の根拠

|サウンドテスト|PS archive|SS record|状況|
|---|---:|---:|---|
|55|44|48|起動時の要求とスクリプトの用途が対応。追加候補|
|56|55|未確定|曲名・対応先を調査中|
|57|56|置換対象外（本編未使用）|本人同定「とべ！グレンダイザー」。データのみ収録との本人確認。追加サウンドテストではPS原版を維持|
|58|57|置換対象外（本編未使用）|本人同定「勇者ライディーン」。データのみ収録との本人確認。追加サウンドテストではPS原版を維持|
|59|67|61|武器0x76の要求とSSの同一武器素材を呼ぶスクリプトが対応。追加候補|
|60|68|未特定|ゲーム開始時、タイトル描画直前に流れる曲。SS版にも同じ場面・曲があるとの本人確認。PS起動スクリプトに要求78あり。SS側データを調査中|

No.55〜60は本プロジェクトで追加した番号であり、原版の正式な曲名付きメニュー6曲ではない。曲名欄の044/055/056/057/067/068はPS archive番号。既存53項目と追加No.54は既にSS化済み。

No.55はPSスクリプト80016d19の要求48→archive44、SS起動スクリプトTSR展開後0x8e3dの要求48を照合。SSの初期保存要求も48。[読取コード](../tools/inspect_f_extra_cues.py)／[数値根拠](../manifests/extra-cues-20261102.json)。旋律の完全一致や音質の受入を示すものではない。

No.59はPSの武器override表8012cb60で武器0x76→要求61→archive67。SSのTSR展開後0x7086に曲61を要求してから同じ武器素材0x76をロードする短いスクリプトがある。opcode68/sub29は直後の2byteを15bitの素材番号として読む。対象を含む18件で武器素材番号と曲要求がPS表に一致する。[読取コード](../tools/inspect_f_weapon_cue.py)／[数値根拠](../manifests/weapon-cue-20261102.json)。したがって追加6項目を一律に未使用扱いすることは誤り。

## MUSIC56_TRIAL01

[Drive配布フォルダー](https://drive.google.com/drive/folders/1EfTkJBvoAswoN-xJoQ4VZrhw0-Ag5KgW)。4分割ZIP（`.zip.001`〜`.004`）を同じ場所へ保存し、`.001`から展開する。追加2項目の試験版であり、全60項目の完了ではない。

`menu56-extra-cues`でPS44→SS48、PS67→SS61を追加。既存54項目の割当・音量方針を継承。stage24の演奏状態/BSSが以前のskip配置へ32byte重なるため、skip全体を805c0000へ移し、曲時計・待機時演奏の状態参照をBGM buildのsymbolから結合する。旧54項目の既定値で生成したskip.binはBATTLE_SKIP06とbyte一致した。

通常DuckStation、8MiB、CPU100%で新媒体を通常起動して確認した。旧ステートへ新メディアを挿しても新コードの確認にはならない。[実行記録](../manifests/music56-runtime-20261102.json)。No.55→59→停止→59再開→58原版→54変換曲で、採取状態の演奏待ち・bank待ち・faultは0。最後にゲーム内セーブから実マップへ再開し、record38の再生とコード全範囲・native hook58件の一致を確認した。新配置での戦闘自体は別途再試験しておらず、全場面の受入ではない。既存の待機処理host testは既定配置とstage24配置の両方でUBSan通過。

## 未確定箇所と判断の限界

No.56〜58の譜面について、SSの65 recordおよび別のENDING.SEQとの短い旋律検索だけでは対応を決められなかった。編曲差・和音の並びで一致検索が失敗し得るため、検索失敗をSS収録なしの証明には使わない。その後、本人はNo.57/58について「どちらも使われていない。曲が入っているだけ」と確認した（2026-11-02）。この2項目は本編未使用の残存データとして整理し、本編BGMの未対応曲には数えない。追加サウンドテストではPS原版を維持する。これは本人確認に基づく用途分類であり、SS音源の不存在を静的解析で証明したという意味ではない。残る確認対象はNo.56の用途・対応先と、No.60のSS側の対応先。No.60はタイトル描画直前に流れる曲との本人確認を得ており、PS起動スクリプト80016d94の要求78→archive68と整合する（2026-11-02）。その後、本人はSS版にも同じ曲があり、同じくタイトル表示前に流れると確認した（2026-11-02）。さらに本人は、その曲はMUSIC56のNo.55の後に流れる別の曲だと確認した。SS側の起動スクリプトではrecord48の要求の後にrecord49の要求があるが、これだけではPSのNo.60と同じ音源の番号は確定できない。SS側データを特定してから移植する。配布物の56変換／4原版という内訳は変わらない。

原本・抽出音声・画像・ステートは非公開領域で保持する。

## 再生成

`RESTORED`は復元済みworkspace、`PRIVATE=$RESTORED/srwf-recovery/private`。原本と既存のhash固定入力が必要。各出力先は未作成であること。配布用の統合はstage24のprivate媒体名を照合する。

```sh
python tools/reconstruct_preview08_probe.py --workspace "$RESTORED" \
  --generated "$PRIVATE/menu56-converted" --out "$PRIVATE/menu56-build" \
  --profile menu56-extra-cues --soundselect-extension \
  --phrase-report "$PRIVATE/mapping-phrase-evidence/reports/PHRASE_EVIDENCE.json" \
  --effect-report "$PRIVATE/effect-diagnostic/generated-20261031/report.json" \
  --short-report "$PRIVATE/short-phrase-20261031-audit/short-report.json" \
  --stale-voice-overlay "$PRIVATE/f38-stale-fix-overlay/srwf_layer_native.c"
python tools/build_rebuild_stage1.py --workspace "$RESTORED" \
  --baseline "$PRIVATE/menu56-build" --out "$PRIVATE/rebuild-stage24-core01" \
  --async-bank --compile-prepared --async-rr0 --fast-stop --bounded-queue \
  --scope-bank --retire-release --fade-tails --single-voice --voice-index \
  --main-ticks --protect-pending-keyon --protect-active-keyon \
  --asset-variant "$PRIVATE/no10-sample5-density4-20261101/asset-variant.json" \
  --checked-dsp2 "$PRIVATE/family-pack-work/dsp2-solution/candidate-stage/recheck-20261101"
python tools/assemble_f_diagnostic.py --workspace "$RESTORED" \
  --build "$PRIVATE/rebuild-stage24-core01" --raw "$PS_RAW" --cue "$PS_CUE" \
  --effect-report "$PRIVATE/effect-diagnostic/generated-20261031/report.json" \
  --short-report "$PRIVATE/short-phrase-20261031-audit/short-report.json" \
  --out "$PRIVATE/rebuild-stage24-media01"
python tools/build_f_skip_input_probe.py --workspace "$RESTORED" \
  --state "$PROMPT_STATE" --out "$FRESH_PRIVATE/skip" \
  --display --display-packets --portrait-reuse --song-clock --main-yield \
  --fastmem --prologue --base 0x805c0000 \
  --bgm-build "$PRIVATE/rebuild-stage24-core01"
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED" \
  --skip "$FRESH_PRIVATE/skip" --bgm-media "$PRIVATE/rebuild-stage24-media01" \
  --out "$FRESH_PRIVATE/media" --write-media
```

`PROMPT_STATE`は従来の固定prompt（SHA256 `1ad48b2f28ae99c5a011c9d345dc143e3a84ada8e7c61c600e586af73107f72f`）。元MAP表示資産の抽出だけに使用し、別BGM配置で旧コードのinput.savは出力しない。
