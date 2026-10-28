# SS BGM試験の現在地

確認日：2026-10-28。これは解析checkpointであり、改修媒体・再生成功報告ではない。

## 確定した入力

非公開Driveのユーザー原本3点を各4分割から復元。全ZIP CRC、CHD raw/overall SHA1の検証が成功。CHD SHA256は[正本manifest](../manifests/music-trial.json)に保持。原本を変更せず、抽出物はprivate/のみ。Gitにはゲーム由来の実行ファイル・楽曲・音色・ディスクを保存しない。

|対象|実媒体から確認した識別|トラック|
|---|---|---|
|PS1 F|ISO volume SLPS_01727|MODE2_RAW、AUDIO|
|PS1 F完結編|ISO volume SLPS_01924|MODE2_RAW、AUDIO|
|SS F|ISO volume THE_SUPER_ROBOT_WARS_F、sound driver Ver-2.2.0|MODE1_RAW、MODE2_RAW、AUDIO|

SSファイル名はRev B (21M)だが、この表の識別は実際のヘッダから得た。音声トラックの存在をBGMがCD音声である証拠とはしない。

## 実データに基づく形式

- SS `BGM.BIN`：65レコード、先頭0x410バイトは16バイト単位のBE32境界表。各レコードはtone、sequence bank、DSP。全65件で構造照合成功。各sequence bankは1曲（bank内song=0）、PPQN480。DSPは各0x540バイト。`SDDRVS.TSK`の0x1020にVer-2.2.0文字列。
- PS1 F：80組の自己相対start/end表。F完結編：80個の自己相対境界表。内部も自己相対でSEQとVH/VBを指す。標準SEQ/VAB署名、VH寸法、sample-length総和とVB実寸を照合するコードを用意。
- 上記は構造の検証であり、SS音色・エンベロープ・DSPをPS1で忠実に再現できたことを意味しない。音源サイズからSPU領域の予約可否を決めない。SE/voice allocatorと同時利用は別途実測する。

SS sequenceの自作fingerprint parserでは65件を認識済み終端まで解析（61件は最初のループ、4件は終了）。9件のsyntheticチェックを通過。未知opcode/曖昧な値/境界外参照はfail closed。音符時刻・pitch・duration比較用であり、音色・ADSR・音量・DSPの再現器ではない。

## 試験曲の識別ゲート

指定は「正調 ミオのじょんがら節」、提示番号32。archive ordinal、bank、bank内songを別々に扱う。**曲名とレコードの対応は未確定**。32→31/32の決め打ちは禁止。文字列検索不一致は曲が存在しない証拠ではない（独自符号化・圧縮・画像の可能性）。原版の曲名付き選択とロード先、または確実な曲名付き参照と音符/試聴の対応を確立してmanifestのidentityを更新するまで、対象曲変換成功と称さない。

## 実行方法（原本は別途非公開で用意）

```sh
python tools/disc_inventory.py PRIVATE/disc.bin --extract PRIVATE/files --json PRIVATE/inventory.json
python tools/ss_analysis_bgm_inventory.py PRIVATE/ss-files --output PRIVATE/ss-inventory.json
python tools/ps1_analysis_archive.py PRIVATE/ps-f/BGM.BIN --paired --out PRIVATE/ps-f.json
python tools/ps1_analysis_archive.py PRIVATE/ps-f-final/F_BGM.BIN --out PRIVATE/ps-f-final.json
python -Werror::ResourceWarning -m unittest discover -s tools -p 'test_disc_inventory.py' -v
```

disc_inventoryのsynthetic試験はMODE1/MODE2、両endian値不一致、PVD欠落を対象。実媒体3点のinventoryは成功。これは全ゲーム進行試験ではない。

## 次の合格条件

1. 試験曲の正同定（原本hash、archive/bank/song、根拠）。
2. 音符、tempo、loop、音色/PCM/ADSR/DSPの解析。未対応命令は黙って落とさず検出。
3. 自作コンバーター＋PS1標準CPU/SPUドライバ。既存BGM停止・SPU領域/発音枠の所有・SE/voice共存を明示。
4. ゲーム内の音色/編曲/tempo/loop、通常操作、遷移、SE/voice同時利用、CPU負荷、RAM/SPUを確認。媒体ファイル一致と実行結果は別ゲート。
5. 両作品への展開可能性を示した後に全曲移植の採否。現時点では全曲移植確定でも技術的不成立でもない。

戦闘スキップはREADMEの確定要件のまま。先行作から引き継ぐのは表示資源の退役と結果確定の境界、実媒体整合、全入力経路の受入であり、他作アドレスの無検証移植ではない。
