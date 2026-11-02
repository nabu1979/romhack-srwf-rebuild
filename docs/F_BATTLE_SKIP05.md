# BATTLE_SKIP05_TRIAL01：プロローグのR1早送り

2026-11-02。[Drive配布フォルダー](https://drive.google.com/drive/folders/1yPV1QsRPfmUcI_DcWPykCnO0rUJRa1d8)。新規ゲームのプロローグで**R1を押している間、文字と演出を最大6倍**で進める。離すと通常速度。BGMの速度は通常のまま。従来のSTART／○による全文スキップも残す。終了フェードと後続のキャラクター選択は通常速度で処理する。

通常DuckStation、RAM 8MiB、CPU100%。4つの`.zip.001`〜`.004`を同じ場所へ保存し、ZArchiver等で`.001`から展開する。旧ステートは旧コードを復元するため、新CHDから通常起動する。継続プレイにはゲーム内メモリーカードセーブを使う。[配布識別情報](../manifests/battle-skip05-trial01-drive.json)／[検証記録](../manifests/battle-skip05-runtime-20261102.json)。

## 実装

[SRW3の6回更新方式](https://github.com/nabu1979/romhack-srw3-rebuild/blob/6f8c633f5d7e9edb1cf815f1d03f5bf0807ceb45/analysis/ps1-ui/opening-telop/chd-six-update/README.md)を参照。共通するのは、プロローグの内部時間だけを進め、描画・BGM・主シナリオを多重実行しない設計。Fの副VMは8 threadで、SRW3の16 threadとは異なる。F固有の処理・入力・終了待ちへ接続した自作Cコードを追加した。

- 原callbackの最後のvisual update呼出し`800f0054`だけをhook。元の更新を1回呼び、その後に最大5回、8 threadと4つの演出更新を順に実行する。描画・GPU送出は元callbackで1回。
- 主VM待機位置`80191abf`、8 thread、入力待ちthreadのPC/opcodeを確認。専用プロローグ以外には追加更新しない。タイトル・スタッフ表示等の共有callback利用者も通常更新のまま。
- R1保持はFの`8014563c`のmask`0008`。START／○の保持・新押下を優先し、入力threadが終了待ちへ移ると早送りを止める。
- signal `state+0xa28`が非zeroになったら、そのlogical update後に追加反復を終了。通知をクリアせず、主VMに渡す。原callbackのtask解除・render・cleanup経路を置換しない。
- BGM素材54曲と04の待機協調処理・高速コピー・顔対策・戦闘スキップを維持。追加前の04は、新オプションなしでbyte一致再生成できた。

`--prologue`を追加して生成。native hook58、wrapper3808/4096byte、core3725312byte。コード・状態は`80588000`のMAP script直前までに収まり、ビルド時に重なりを拒否する。**この領域の余白は僅かなので、次の機能追加で境界検査を緩めないこと。**

## 有限の検証

同じ04プロローグ保存状態から、live BGMとゲーム状態を保持して05を導入した。元core・全code・hookを照合し、実行中のnative waitへの戻り先が同じepilogueであることも確認。再生成した試験入力はbyte一致。

|同じ241 VSyncの区間|callback回数|追加logical update|BGM callback|
|---|---:|---:|---:|
|R1保持|241|1205（合計1446＝6倍）|241|
|R1解除後|241|0|241|

両区間とも未処理tickは始点・終点0、開始前tickの除去0。これは譜面時計の計測で、全パートの音質比較ではない。

- R1を保持して最後まで進み、自然終了後にキャラクター選択へ到達。R1を持ち越しても追加更新数は増えず、解除後も同じ選択画面を維持。
- STARTと○の両方で全文スキップし、キャラクター選択へ到達。○はR1との併用も確認。
- 固定プロローグ試験の各保存点でBGM fault0、bank pending/fault0、core・hook一致。
- C/UBSanで5回上限、更新順、R1解除、START／○の保持・押下優先、対象外場面、state範囲、thread数、通知保持、終了threadへの移行を検査。既存の顔・skip・wait・fastmemのC/UBSanとPython契約3検査も通過。
- 残件の場面遷移を再確認：同じ通常戦闘→マップ復帰で最大callback間隔は5 VSync、600 VSyncで譜面10.001秒、1200で20.001秒。04の改善を維持。新しい全ステージ性能検証とは扱わない。
- 新CHDから旧ステートなしで起動し、デモ→タイトル→新規ゲーム→R1早送り→キャラクター選択に到達。新core・hookを保存状態で照合、BGM／bank fault0・pending0、顔表示あり。
- 同じ移動後最終確認から□を実行し、受付・省略・元計算・元確定が各1回、表示fault0で復帰。プロローグ追加更新は0。
- CHD内部SHA1、CHD再展開BINのSHA256、4分割ZIPの検査・展開CHDのSHA256を照合。Driveの6ファイルも名前・サイズ・親folderを読戻し一致。

## 再生成

非公開原本・識別済みステートが必要。媒体・音源・画像・ステートはrepoに含めない。

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$PRIVATE/skip" --display --portrait-reuse --song-clock \
  --main-yield --fastmem --prologue --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED" \
  --skip "$PRIVATE/skip" --out "$PRIVATE/media" --write-media
python tools/prepare_f_prologue_candidate.py \
  --state "$STATES/stage22-mainyield-cold04-character.private.sav" \
  --from-package "$BATTLE_SKIP04_PACKAGE" --to-package "$PRIVATE/media" \
  --music-build "$STAGE22_CORE/build.json" --out "$PRIVATE/prologue.sav"
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
  -fno-sanitize-recover=all driver/skip/test_f_prologue.c -o /tmp/test_f_prologue
/tmp/test_f_prologue
```

試験入力の古い`cold04-character`という名前はキャラクター選択を意味しない。実際はプロローグ表示中で、SHAをツールに固定した。今回のR1は通常DuckStationの設定でKeyboard/Eに対応する。実行記録の保存はF2の後に約1秒待つため、保持中の保存から解除後の保存までの差には解除前の更新も含まれる。上表は保持中同士／解除後同士の保存を比較した値。

## 残作業

[現行の残作業](F_REMAINING_20261102.md)を参照。05のAndroidでの体感、全場面・長時間、特殊戦闘・取消／再選択、既知のデモ経由コンティニューのbank待ち、No.55〜60は未完了。変換済み54曲の暫定受入を全曲完成としない。
