# REDESIGN05_TRIAL01

2026-11-01。通常DuckStation、8MiB RAM、CPU100%向け試聴版。
[Drive配布先](https://drive.google.com/drive/folders/1Q-HtwdvwM7e8MzEnj9AC8JR0Y29QXxOn)／[識別情報](../manifests/redesign05-trial01-drive.json)。

REDESIGN04の42ルートから54ルートへ拡大した。元のサウンドテスト53項目と追加No.54をSS版へ置換し、追加No.55〜60はPS原版を保持する。F全場面・全曲音質の完成宣言ではない。

No.12はPS「νガンダム」枠をSS「メインテーマ」へ置換する版差候補。両者を同一楽曲と認定していない。残り52項目は原作メニューのタイトル照合に基づく。No.9には条件を再検査した専用DSP2行列を接続した。[対応根拠と実装](F_SOUNDTEST_TITLE_MAPPING.md)。

## 検証範囲

- stage20（52ルート）では全60項目を連続選曲。各観測点で演奏・bank待ち・faultなし。割当要求18,587回、失敗0。No.6で保護を緩める1回限定fallbackが10回あり、全音保持の証明にはしない。
- stage21では新規No.9の再生、原版No.12への切替、No.9再再生、No.20到達を確認。専用計算器のホスト比較は11,772発音・6,036制御をUBSan付きで検査。
- 最終stage22では新規No.12を新規起動から再生し、SS3への結合を確認。source tick19940の保持7音はすべてnative live。[発音状態](../manifests/no12-stage22-gates-20261101.json)。
- stage22の新規ゲーム・スーパーロボット系冒頭で、敵phase2の機械獣トロスD7対ボスボロットの通常戦闘を確認。SS14がbound=1のまま被弾・反撃・マップ復帰・経験値+19・次のガラダK7の攻撃へ進行した。7保存点でfault・bank待ち・MAIN未消化0、累計21,165発音要求で割当失敗／fallback0。[状態・録音識別情報](../manifests/stage22-runtime-20261101.json)。今回の通常戦闘BGMはSS14であり、追加No.12の戦闘検証とはしない。MAIN最大未消化1818は起動・メニュー・idleを含む累計値で、演奏中の最悪遅延を測定した値ではない。
- No.12のSS先頭10秒比較は包絡相関0.9977、クロマ0.9272、PS/SS RMSは0.1270/0.2962、高域8〜16kHzは−16.03dB。保持音があることと音質一致は別で、音量・音色差が残る。[元音量の比較](../manifests/no12-stage22-audio-20261101.json)。
- CHD内部検証、CHDから復元したrawのSHA256一致、4分割ZIP検査、ZIPから展開したCHDのSHA256一致を確認。Drive上の6ファイルの名前・サイズ・親フォルダも確認した。Drive側digestは取得できておらず、公開SHA256は手元の実バイトから算出。

これらは識別された別ビルドの有限検証であり、stage22で全60項目を再走査したという意味ではない。

## 残る音質差と参照音源

No.10は原本から再変換し、継続音の所有権保護とsample5の保存密度変更により高域不足が縮小した。No.20の冒頭音声はADPCM符号化だけでは約−0.002dB、PS補間を含めた孤立音源では約−0.52dBであり、強い聴感差の説明には足りない。根拠なく個別音量を増やしていない。[調査記録](F_REMAINING_20261101.md)。

No.37の参照に共通SE0のtone bank2を追加した対照を生成した。元hostのmixer bank選択と5つのcommand88を反映し、return5はEFからEDへ変化する。SS6〜16秒のRMSは0.05368→0.05329と小差で、PSとの差は解消しない。全体長の違うWAVの全体RMS同士は比較していない。[対照結果](../manifests/no37-common-se-reference-20261101.json)。参照条件だけで解決したとは扱わず、メモリを持つSS DSPとPS側リバーブ／ミックスの差は残件とする。

原本からの参照生成を `tools/build_f_original_reference.py` に保存した。元SSのdriver・tone・sequence・DSPバイトを保持し、実行前に入力hashとDSP初期化barrierを検査する。ゲーム全体／実機の録音ではなく、元driverの隔離実行である。

```sh
python tools/build_f_original_reference.py --record 36 \
  --inputs "$PRIVATE_SS_FILES_WITH_SE" --output "$NEW_PRIVATE_REFERENCE" \
  --common-se0 --harness "$SSF_REFERENCE_HARNESS" --seconds 20
```

必要な入力は `0`, `BGM.BIN`, `SDDRVS.TSK`, 共通SE対照の場合は `SE.BIN`。パス要素に `private` を含む新しい出力先を指定する。同じNo.37条件の再生成WAVはSHA256 `d0ca88da4011e1502096dfd19549a10f900630cfd684a2bbaa252d9178dc9f5b` で一致した。原本・PCM・ステートは非公開領域に保持する。

## 使用方法と未完了

4つの `.zip.001`〜`.zip.004` を同じフォルダへ保存し、分割ZIP対応のAndroidアプリで `.zip.001` を開く。拡張子をz01へ変更しない。旧版ステートは使わず、新CHDから起動する。

残るのは追加No.55〜60の対応根拠、No.20の声とNo.37のエフェクト／ミックス、追加曲を含む音質・ループ・長時間／全戦闘・Android確認。未確定曲を弱い類似度だけで割り当てず、音質差を全体ゲイン補正で隠さない。
