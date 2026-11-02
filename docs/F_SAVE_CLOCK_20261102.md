# ゲーム内セーブ後のBGM早送り

対象はSLIM01_TRIAL01。本人はゲーム内メモリーカードへの保存中に曲が止まり、完了後に停止時間分を早送りする症状を報告した。DuckStationのステートセーブではない。

## 原因

演奏tickはIRQで投稿し、MAINが消化する。従来のVSync待ちへの協調処理は、BIOS内で完了を待つ同期ファイル操作には入れない。保存中にもtickの投稿は続き、MAINへ戻ると譜面が溜まったtickを消化していた。

元EXE SHA256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`で、`80056710`はファイル作成／open／seek／write／closeを行う。writeは`8010f6dc`のBIOS B0:35経由。通常ゲームセーブのVM handlerは`8006a880`、表の登録先は`8012802c`。

SLIM01を通常起動して得たセーブ直前状態に、カウンターだけを加えた私有診断を行った。元の保存処理と戻り値は変更していない。

|計測範囲|開始posted/taken|終了posted/taken|結果|
|---|---|---|---|
|ファイル書込み関数|16973 / 16800|17229 / 16800|0：成功|
|保存VM handler|15760 / 15570|16017 / 15570|0x6006：成功|

書込み中だけで256～257 tick（約4.3秒）、handlerへ入る時点でも173～190 tickが残っていた。後者の記録では保存完了時の待ちが447 tick（約7.45秒）。MAIN側のtakenは全区間で不変だった。書込み本体だけを対象にしても、直前の同期カード操作による待ちが残る。

## 修正

`SAVE_CLOCK01_TRIAL01`はSLIM01を基準に、保存VM handlerの登録先1か所を専用adapterへ向ける。元handlerをそのまま呼び、その結果を変更せず返す。戻る際、割込みを排他した上で、溜まった譜面用tickを消化済みにする。物理時刻はその分進め、譜面の進行位置と端数を保持する。

保存中の一時停止は残る。完了後の早送りをなくし、止まった位置から通常速度で再開する。通常再生中のtickに上限を掛けたり、IRQ内へ発音処理を移したりはしない。失敗した保存でも元のエラーを返し、待機時間を早送りで再生しない。将来handler内でMAIN演奏を進める構成になった場合はtakenの変化を検出し、この補正を適用しない。

初回の修正候補では457 tickを保存終了時に除外。以後180 tickに対して譜面1504 stepが進み、通常の比率44100/5280と一致した。これは同じ直前状態を使った差し替え診断であり、通常起動の確認とは分ける。

専用adapterは`805cc840`から既存core末尾の未使用領域へ配置。旧code/BSS、戦闘スキップのpacket、曲素材とディスクのファイル配置は維持する。native hookは58→59か所。保存要求へ至るVM処理やカードの結果・リトライは書き換えない。

## 検証・配布

実装を使ったホスト検査で、成功・保存エラー・カウンター一周・物理tick飽和・割込み状態保持・想定外のMAIN進行の6条件を検査。通常DuckStation、8MiB RAM、CPU100%の通常起動で保存・再開・メモリーカード再読込みを確認した。

通常起動の保存記録は開始posted/taken=22419/22260、終了22677/22260、結果0x6006。完了時の417 tick（約6.95秒）を除外し、その後240 tickに対して譜面2004 step進行（通常比率の期待値2004.55）。再起動から今回保存したカードを読み込み、マップ復帰とBGM再生を確認した。3状態とも全code範囲・59 hookが媒体に一致し、faultと未消化queueは0。最初の再読込み直後の採取はCD要求が進行中だったため、完了を待った状態で判定した。

[診断・ホスト検査](../manifests/save-clock01-diagnosis-20261102.json)／[実行結果](../manifests/save-clock01-runtime-20261102.json)／[配布と識別情報](../manifests/save-clock01-trial01-drive.json)。全ゲームの全保存経路・Android聴感の受入までは含めない。

ZIPの`.001`～`.004`を同じ場所へ保存する。ダウンロード後の先頭名が`.zip.001.zip`なら、末尾の余分な`.zip`を除いて`.zip.001`へ戻す。旧ステートは旧コードを復元するため、新媒体は通常起動してゲーム内セーブから再開する。

## 再現

復元済み私有workspaceとSLIM01の媒体・build.jsonが必要。SLIM01のrawは配布CHDからchdmanで復元できる。

```sh
python tools/test_f_save_clock.py
python tools/build_f_save_clock.py --workspace "$RESTORED" --out "$FRESH_PRIVATE/adapter"
python tools/assemble_f_save_clock.py --workspace "$RESTORED" \
  --baseline "$SLIM01_MEDIA" --adapter "$FRESH_PRIVATE/adapter" --out "$FRESH_PRIVATE/media"
python tools/verify_f_save_clock_runtime.py --media "$FRESH_PRIVATE/media" \
  --music-build "$RESTORED/srwf-recovery/private/rebuild-stage25-core01/build.json" \
  --states "$PRIVATE_STATES" --out "$FRESH_PRIVATE/runtime.json"
```

通常起動した媒体でセーブを完了し、`stage22-saveclock-cold-saved.private.sav`、数秒後の`stage22-saveclock-cold-later.private.sav`、再起動からゲーム内セーブを読み込んだ`stage22-saveclock-reloaded-settled.private.sav`を私有領域へ採取する。保存中のステート採取はDuckStationが拒否するため、その際に残った以前のステートを保存完了の証拠として扱わない。
