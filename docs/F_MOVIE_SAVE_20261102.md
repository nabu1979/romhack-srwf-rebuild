# MOVIE_SAVE01：動画再生とカード待機中のBGM

本人はMOVIE_SAVE01の動画とセーブの改善を確認した（2026-11-03）。確認報告は全場面の保証を意味しない。

SAVE_CLOCK01を基準に、スーパー系第1話の動画処理と、カード保存中に最後の音が鳴り続ける問題を修正した。曲素材、戦闘スキップ、画面修正は継承する。

## 動画

本人提供state SHA256 `5e1f561bb1fe87fa53a122d1556448db9726547b03f62a80cd44eb46ee75d0a8`のコードとhookはSAVE_CLOCK01に一致。native STR処理のDrawSync待ちから協調MAIN処理へ入り、動画中も独自BGMの譜面処理を続けていた。動画は連続CD読出しで、終了後のcleanupまでXAが進むため、処理の遅れは隣接動画の音声へ達する要因になる。

native動画関数`8006645c`の唯一の呼出し`800f6110`をadapterで包む。動画中は独自BGMをPauseし、MAIN演奏対象から外す。元の動画関数・引数・終了判定・XA制御はそのまま呼ぶ。終了後は待機tickを譜面へ持ち越さず、元のPause/bound状態を復帰する。

|同じ動画直前stateからの比較|観測のみ|修正候補|
|---|---:|---:|
|動画関数内VSync|2320|1811|
|60Hz換算|38.67秒|30.18秒|
|終了フレーム|438|435|
|終了時の譜面待ち|872 tick|0（1811 tickを除外）|

修正側は15fpsの映像と会話への復帰を確認。MOVIE01中間媒体を通常起動し、スーパー系新規開始からも1811 VSync・終了435フレーム・queue/fault 0を確認した。最終媒体は同じ動画adapterを保持する。receiptの`timeouts`は通常の空読み待ちも数えるため、障害数として扱わない。音声の相互相関による隣接動画混入の判定は確証を得ていない。本人は動画の改善を確認した。終端音声の個別評価については詳細な報告を受けていない。

## カード保存中はBGMを無音にする

元ゲームは保存中もBGMを継続する。一方、現行移植版はMAINで演奏し、同期BIOS操作の内側ではMAINが動かない。過去のカード待ち中の演奏継続では読込み失敗も記録されている。今回は本人指定の代替策「継続できなければ完全に止める」を実装した。非同期カード処理への全面変更はしていない。

保存handlerだけでなく、その前の同期ディレクトリ処理`800564f8`と非同期card-info待ち（状態1/3）にも停止を適用する。独自BGM所有voiceだけに既存の高速releaseを適用してからPauseし、最後の音を残さない。SE/XA用voiceは対象外。同期処理の完了時は待機tickを破棄し、譜面位置を保持して通常速度で再開する。非同期待ちは世代番号を確認し、曲が切り替わっていた場合に古い曲を再開しない。元の保存処理、引数、戻り値を保持する。

状態差替え診断では保存成功画面へ到達。pause/resume各3回、error/lease/queue/faultは0。PCM録音は保存中に無音となり、保存後に音声が戻った。途中の短いメニュー効果音はBGMの残音とは分ける。通常起動からも保存成功を確認し、pause/resume各6回、error/lease/queue/faultは0。録音の2.2〜6.5秒と6.7〜11.0秒はPCM全サンプルが0で、途中は短い効果音。再開後582 tickに対して4861 step（期待4861.02）進行した。さらに通常起動し直して今回保存したカードからマップへ復帰し、queue/fault/error/lease 0を確認した。実測は[実行manifest](../manifests/movie-save01-runtime-20261102.json)に記録する。

## 配置と検査

動画adapterは`805ccb00`、カードadapterは既存の未使用領域`805c3000..805c4000`へ配置。既存MAP scriptは`805c4000`からで重ならない。native hookは62、loader本体3888byteで4096byte以内。媒体の曲データとISO extentは不変。sector全体の書戻し照合、CHD verify、CHD→raw hash、分割ZIP検査と展開CHD hashを確認する。

ホスト検査は実装Cを使用し、動画の7条件（引数・結果、既存Pause、エラー、clock wrap、排他）と、カードの保存成功／失敗、ディレクトリ、非同期待ち、既存Pause、世代更新、排他を検査する。有限の実測であり全ゲームの保証ではない。

## 再生成

復元済み私有workspaceとSAVE_CLOCK01のcore/build/rawが必要。媒体がない場合は既存Drive配布CHDからrawを復元する。公開repoへ媒体・RAM・PCMを入れない。

```sh
python tools/test_f_movie_clock.py
python tools/test_f_card_silence.py
python tools/build_f_movie_clock.py --workspace "$PRIVATE_WORKSPACE" --out "$PRIVATE_OUT/adapter01"
python tools/assemble_f_movie_clock.py --workspace "$PRIVATE_WORKSPACE" --baseline "$SAVE_CLOCK01_MEDIA" --adapter "$PRIVATE_OUT/adapter01" --out "$PRIVATE_OUT/media01"
python tools/build_f_card_silence.py --workspace "$PRIVATE_WORKSPACE" --out "$PRIVATE_OUT/card01"
python tools/assemble_f_card_silence.py --workspace "$PRIVATE_WORKSPACE" --baseline "$PRIVATE_OUT/media01" --adapter "$PRIVATE_OUT/card01" --out "$PRIVATE_OUT/media02"
```

出力先は`private`を含む新規ディレクトリ。全builderは基準hash・配置・元命令を検査する。通常DuckStation、RAM 8MiB、CPU100%。旧ステートは旧コードを復元するため、新CHDを通常起動してゲーム内セーブから再開する。

[配布とhash](../manifests/movie-save01-trial01-drive.json)／[Drive](https://drive.google.com/drive/folders/1zU7eP2BrLUOwAe_GIJwlIgR48JetqtWI)。`.zip.001`〜`.004`を同じフォルダへ保存し、`.001`を展開する。先頭名が`.zip.001.zip`なら末尾の余分な`.zip`を除く。
