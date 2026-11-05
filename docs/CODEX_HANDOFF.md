# Codex 引継ぎ：F SS版BGM移植・Preview08

**完結編の最新進捗（2026-11-05）：** 前版の曲・戦闘スキップは本人が正常動作を確認。未移植だったR1プロローグ早送りを追加し、BGM速度を保った最大6倍更新・解除・自然終了を確認した。起動EXE名を分け、DuckStationの識別名は完結編 `SRWFFMODEXE`、F本編 `SRWFMODEXE`。新識別名での通常起動と既存カード読込みも確認。[記録](F_FINAL_PORT.md)。

完結編の最新試験版：[SRWFF_SS_PROLOGUE01_TRIAL01（Drive）](https://drive.google.com/drive/folders/1msj0aXvfCS2spe3ZA4NOSk2O736TPq3X)。4分割ZIPを同じフォルダーへ保存し`.zip.001`から展開（`.zip.001.zip`なら最後の`.zip`を削除）。通常DuckStation・8MiB・CPU100%。新CHDを通常起動する。ゲーム別カード設定の場合は完結編の既存カードを割り当て直す。初期検証に約1分以上。F完成版は変更していない。

**2026-11-03：本人指示でFはいったん完成。次の対象はPS版F完結編のSS版BGM移植と戦闘スキップ。** Fの基準は `7fe0f91`／MOVIE_SAVE01_TRIAL01。同じrepoで完結編の媒体・実装・配布を分ける。[完結編の進捗](F_FINAL_PORT.md)。以下の「F完結編は後段／対象外」は過去の方針。

完結編の現行private生成物はresident11／boot11、display04。media-prologue01-serialのraw SHAはea3f683e9e847b73c79114a41196c6df4f6ae14bbbef208adcde46a62575413b。rawと単独CHDは検証済みrelease-prologue01-serialのZIPへ集約。原本＋boot11から再生成も可能。旧shared-serial媒体の再現時のみassemblerの`--legacy-shared-serial`を使う。旧診断stateとresident世代を混ぜない。残件は未移動攻撃／特殊武器／動画終了、全曲聴感、62枠外の14 native cueの用途調査。archive68はFのタイトルファンファーレとbyte一致するが原版を維持。F完成版は変更しない。

**現在の入口：2026-11-02 [MOVIE_SAVE01_TRIAL01](F_MOVIE_SAVE_20261102.md)**。SAVE_CLOCK01を基準に動画adapterとカード無音化を追加。動画再生中の独自演奏を休止。カード保存中は最後の音を残さず停止し、後で通常速度に復帰。連続再生ではなく本人指定の代替策。[配布](../manifests/movie-save01-trial01-drive.json)／[実測](../manifests/movie-save01-runtime-20261102.json)。旧ステートは使わず通常起動する。本人は動画とセーブの改善を確認した（2026-11-03）。動画終端の隣接音声についての個別評価は未報告。

**前版：2026-11-02 [SAVE_CLOCK01_TRIAL01](F_SAVE_CLOCK_20261102.md)**。SLIM01にゲーム内セーブ後のBGM早送り対策を追加。保存VM handlerへの1 hookのみ追加し、元の保存処理・戻り値を保持。保存中の一時停止は残り、完了後は通常速度で再開。[Drive識別情報](../manifests/save-clock01-trial01-drive.json)／[通常起動の実行記録](../manifests/save-clock01-runtime-20261102.json)。旧ステートを使わず新CHDを通常起動する。

**前版：2026-11-02 [SLIM01_TRIAL01](F_AUDIO_SLIMMING_20261102.md)**。使用確認済みの対象は56独自BGM＋SSタイトルファンファーレ1項目。使用未確認の旧No.56と本編未使用の旧No.57/58は本人指示で対象外。MUSIC57の素材を維持し、初期試作playerを外したF専用構成を作成。停止・fade・bank・時計・画面修正を維持した。[Drive識別情報](../manifests/slim01-trial01-drive.json)／[検証](../manifests/slim01-validation-20261102.json)／[現行状況](MUSIC_STATUS.md)。本人の狙いは高速化ではなく不具合抑制。実際の障害率低下は未測定。以下は古い各版の履歴。

**過去版：2026-11-02 [BATTLE_SKIP06_TRIAL01](F_BATTLE_SKIP06.md)**。本人は05で既知症状の改善を確認し、武器選択画面の崩れを追加報告。添付ステートと同じ戦闘前状態の比較で、スキップ表示のPOLY_FT4が文字用SPRT_8へ残る問題を確認。GPU packetを専用5120byteへ分離し、BGMの待機処理は変更しない。[Drive識別情報](../manifests/battle-skip06-trial01-drive.json)／[実測・入力hash](../manifests/battle-skip06-runtime-20261102.json)／[残作業](F_REMAINING_20261102.md)。初期のGPU VSync除外案は根本原因ではなく不採用。調査用の16byte header修復も配布版へは入れない。

**前版：2026-11-02 [BATTLE_SKIP05_TRIAL01](F_BATTLE_SKIP05.md)**。本人の追加要望により、SRW3を参考にR1保持中のプロローグ6倍送りを実装。Fの8 thread専用更新と終了通知を保ち、BGMは通常速度。04の待機・コピー対策も継承し、同じ戦闘復帰の最大callback間隔5 VSyncを再確認。[Drive manifest](../manifests/battle-skip05-trial01-drive.json)／[実測manifest](../manifests/battle-skip05-runtime-20261102.json)／[現行残作業](F_REMAINING_20261102.md)。最新ソースは本repoで再生成可能。以下の「未発見」「未対応」は過去の各版についての記録と区別する。

**前版：2026-11-01 [BATTLE_SKIP04_TRIAL01](F_BATTLE_SKIP04.md)**。03の戦闘テンポは本人が改善を確認。残る場面遷移時の停止→早送りとリアル系第1話を調査し、native wait/pollでの限定的MAIN処理と元RAMコピー／消去の高速化を追加。同じ戦闘復帰の最大callback間隔170→5 VSync、MAP演出271→191 VSync。配布・hashは[Drive manifest](../manifests/battle-skip04-trial01-drive.json)、数値根拠は[runtime manifest](../manifests/battle-skip04-runtime-20261101.json)。全場面・Androidと既知のデモ経由bank待ちは残る。

**2026-11-01の最新入口：[BATTLE_SKIP03・再生中テンポ低下の修正](F_BATTLE_SKIP03.md)**。本人は02の顔／冒頭対策を確認したが、主に曲のテンポが遅くなると報告。4 tick超を毎回保留する処理が同一デモで50 tickを失うと確認し、保留を成功Play直後の1回へ限定した。約30秒の譜面進行29.18→30.00秒。新CHDの通常起動・1→2→停止→2再開と4分割ZIPを確認しDriveへ配置。遷移待ちは別件で、同一計測遷移は02の12.72秒→03の22.77秒。デモ経由bank待ちも未解決。以下の旧履歴より最新入口を優先する。

**追加報告の調査：[場面切替の早送り・待機](F_TRANSITIONS_20261101.md)／[顔欠落の再現と修正候補](F_PORTRAIT_20261101.md)**。本人の直前／非表示ステートを受領。会話の顔再利用で共有bufferを誤って再展開し、描画サイズが壊れる経路を確認。保持するopt-in候補と早送り対策を統合し、同じ会話位置・続く8要求・□戦闘を確認した。BATTLE_SKIP02で通常起動と有限の曲切替・停止録音まで進めた。Android・全会話・長時間・全ての停止異音の聴感判定は残る。デモ終了1例のbank lifecycle traceは正常終了で、既知の失敗原因は未特定。

更新：2026-10-31。本人の「きりがいいところでrepoと成果物まとめて」という依頼により、**7曲試聴版の配布と本人の不具合・試聴報告**を区切りとして整理した。今回行ったのは記録と成果物入口の整備。再構成・修正・ゲーム内再検証はまだ行っていない。

**後続作業の追記：** この文書の「まだ行っていない」は上記引継ぎ時点の記録。以降の復元、別版の試験、試聴版と残課題は[復元・検証記録](CODEX_RECOVERY_20261031.md)を参照。本人は報告された切替不具合のみに固執せず、進められる全曲対応作業を進めるよう指定した。また、**今後の本人とのファイルの受け渡しはGoogleドライブを介する**。本体CHDはAndroidで展開できるZIPで届ける。**作業を区切る際は、更新があればリポジトリに反映する**。ゲーム由来の媒体・楽譜・音源・BIOSはコミットせず、自作ソース、識別用manifest、検証結果と残課題を保存する。

## 1. 最初に把握すること

- 目標は **PS1版FへのSS版F全曲移植**。F完結編は後段。サウンドテストから置換曲を聴けることも要件。
- 方式は独自BGMドライバと共通コンバーター。通常のDuckStation本体、**8 MiB RAM設定、CPU 100%**が現行試験条件。8 MiBは本人承認済み。古い「全設定が標準」という説明に戻さない。
- 戦闘スキップの確定要件は[README](../README.md)を維持する。今回の音楽引継ぎ整理で実装完了とはしていない。
- **配布済みCHDと、保存済みソースの世代が一致していない。** ここを解消してから再現・修正の対象版を固定する。
- 65登録のホスト／初期化検証、51許可・14拒否は、全曲のゲーム内再生・音質完成数ではない。

## 2. 手元に残っている成果

### 配布済み Preview08

- ファイル：`SRWF_F7_SS_PREVIEW08.chd`
- 結合後サイズ：**327,087,748 bytes**
- SHA-256：`7321679d732d6ba51f4dd45abe125f18a466ab5c6e68e7805bf160a34c562d29`
- 保管先：[非公開DriveのSRWF / agent-work](https://drive.google.com/drive/folders/1hAWYu3fKoarjhxe4nhbB4DJm8jvRSer0)
- 現物は `.001` ～ `.004` の**生バイト分割**。ZIPではない。番号順の連結で上記CHDになる。
- ファイルID・サイズ・順番は[成果物manifest](../manifests/codex-handoff-20261031.json)。2026-10-31の直接一覧で存在を再確認した。結合ハッシュは10月30日の全リモート読戻し検証記録による値で、今回の整理時にバイナリを再取得して計算した値ではない。
- 本人は10月31日にAndroid上で結合でき、以下の試聴・不具合を報告した。

| Sound Test No. | SS版へ置換した曲 |
| --- | --- |
| 8 | FLYING IN THE SKY |
| 15 | 明鏡止水 |
| 16 | 燃え上がれ闘志 |
| 17 | ゲッターロボ！ |
| 19 | Zのテーマ |
| 47 | THE LAST JUDGMENT |
| 53 | レクイエム |

No.13「JUST COMMUNICATION」は切替・解放待ちが未解決のため**PS原曲のまま**。その他の一覧項目もPS原曲。ミオはこの7登録版には入っていない。

### 保存済みソース

引継ぎ整理直前のmainは [`f7503ed7f5715f41851bef7f7ec5b4bc4cfb3ba2`](https://github.com/nabu1979/romhack-srwf-rebuild/commit/f7503ed7f5715f41851bef7f7ec5b4bc4cfb3ba2)。自作ソース・診断・復元用manifestは存在するが、**このcommitからPreview08と同じCHDを生成できるとは確認できていない**。

10月30日16:41 UTCに保存候補として報告した「7曲版のコード・検証記録54ファイル、約283 KB」は、今回確認したローカル作業場、GitHub main、Drive成果物フォルダーに見つからなかった。完全なPreview08 build manifestや一致するリンクmapも確認できていない。全保存先で消失したという断定ではなく、調査範囲内での未発見。

旧media05のBIN分割・manifest、10月28日のミオ試験版もDriveにあるが、Preview08の代替ソースではない。既存成果はそのまま保持した。

## 3. 本人の再現報告と受入状況

2026-10-31、本人のAndroidでの観察。以下は本人報告であり、今回の担当が再現した実験結果ではない。

| 遷移 | 観察 |
| --- | --- |
| 起動後 No.8 → No.15 | 切替時にフリーズ |
| 再起動後 No.15 → No.16 | 切替時にフリーズ |
| 未変換曲 → 変換曲 | 再生できたが読込みに時間がかかった。曲番号・秒数は未指定 |
| 未変換曲 → 未変換曲 | 通常どおり再生できた |
| 変換曲 → 未変換曲 | 本人側ではまだ報告なし |

No.15は再起動後の1曲目なら再生できた。したがって、曲単体の初期化不能だけでなく、**旧custom音源の終了・退役から次custom音源の読込みへの引継ぎ**を優先して調べるのが妥当。ただし原因未確定。無期限の停止か非常に長い待機かも、経過時間・MAIN進行などで区別する必要がある。

音質の本人所感は「変換した曲は概ねSS版に近いけど鳴らない音が所々あるようだ」。音抜けの曲・時刻は未指定。実際の発音欠落か、音量・音色の差で埋もれるのかは未確定。切替不具合とは別の課題として比較する。全曲の忠実度を受け入れたという意味ではない。

配布時の開発側記録にはNo.8／53の再生、No.13のPS原曲への切替、非ゼロPCMの有限確認がある。ただし全7曲の全遷移・ループ・聴感の合格ではなく、今回の本人報告を打ち消さない。

本人報告の出典：
- [8→15、再起動15→16](https://app.slack.com/archives/D0CB4KXATJS/p1793412310775529)
- [未変換→変換は遅いが成功](https://app.slack.com/archives/D0CB4KXATJS/p1793412643369259)
- [未変換同士は正常](https://app.slack.com/archives/D0CB4KXATJS/p1793412793749999)
- [SS版への近さと音抜け](https://app.slack.com/archives/D0CB4KXATJS/p1793412867260549)

## 4. 復元と診断の入口

### 保存済みソースを読む順序

1. [共通再構成33](../private/astra_f_common_reconstruction_checkpoint33/files/srwf-recovery/private/reconstruction-v5/FROZEN_RECOVERY.md)
2. [ネイティブ再構成106](../private/astra_native_reconstruction_checkpoint106/files/srwf-recovery/private/native-reconstruction-closure-work/RECOVERY_AND_TEST_PLAN.md)
3. [系統別technical checkpoint](../private/astra_family_technical_checkpoint/README.md)
4. [DSP2・clock checkpoint](../private/astra_effect_clock_checkpoint/README.md)
5. [fixed1760・RR0 checkpoint](../private/astra_fixed1760_rr0_checkpoint/README.md)

各README、`CHECKPOINT_MANIFEST.json`、`BASE_SOURCE_REFERENCES.json`、`SOURCE_TRANSFORMS.json`、`RESTORE_VALIDATION.json`が依存・入力hash・復元範囲を示す。依存順に新しい出力先へ復元し、各段階のhashを照合する。歴史資料内の「未承認／未公開」は保存時点の文言で、上記f7503ed7へ実際に保存されたソースの存在を否定するものではない。固定bundleの本文やhashを現状説明のために書き換えていない。

復元スクリプトの完了は**自作ソースの復元**であり、ゲーム・音源素材・BIOS・toolchainの配置やPreview08再現の完了ではない。過去の絶対パスは元作業場の記録なので、新環境にそのまま存在するとは扱わない。

[PS入力復元の識別記録](../private/astra_native_reconstruction_checkpoint106/files/srwf-recovery/private/reconstruction-v5/mapping-inventory/INPUT_RECOVERY.json)：
- 元PS F CHD SHA-256：`4ec1cda36f4ae69394ca8e6a54ac759737bc059dd4d3432524afdc7caeda2937`
- 元 `SLPS_017.27`：1,269,760 bytes、SHA-256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`
- 元 `BGM.BIN`：13,831,376 bytes、SHA-256 `300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb`

これらは原本識別用の既存記録。元PS/SSイメージと必要な生成入力を対応させる。Preview08のhashと混同しない。

保存時の復元手順にはPython 3.12.14／NumPy 2.3.5、SciPy、C/C++ toolchain・binutils、固定Zig 0.16.0、必要時のlibchdr・SS参照rendererが記載されている。実際に使う版・hashは上記の再構成106手順と各source lockを照合する。ソースbundleにはそれらの実行ファイルやゲーム由来入力は含まれていない。

### 切替問題で先に読む箇所

- [MAIN queue gateの過去の因果記録](../private/astra_fixed1760_rr0_checkpoint/files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/main-pump-03/queue-gate/DURABLE_STATUS.md)
- [MAIN pump実装](../private/astra_fixed1760_rr0_checkpoint/files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/native-switch-04/final/src/rr0_main_pump.c)
- [Stopとquietの過去の切分け](../private/astra_fixed1760_rr0_checkpoint/files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/stop-failure-02/quiet-fix/DURABLE_STATUS.md)
- [media04の原因未確定境界](../private/astra_fixed1760_rr0_checkpoint/files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/native-switch-04/CAUSAL_BOUNDARY.md)
- [media05の有限結果](../private/astra_fixed1760_rr0_checkpoint/files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/media-05/05-no17-outcome.md)
- [診断値の意味と適用媒体](../private/astra_fixed1760_rr0_checkpoint/files/srwf-recovery/private/family-pack-work/rr0/resident-diagnostic/native-switch-04/final/DIAGNOSTIC_PROTOCOL_DELTA.md)

保存済み実装では、deferred teardownやheld/seq_closedに応じて次のqueue処理を待たせる。元OpenHead失敗経路は単純な「次回再試行」ではなくqueueをpopするため、割当失敗だけ返す変更では解決しない可能性がある。Sound TestのStopはfadeであり、Close/freeとは異なる。これらは**調査の手掛かり**で、Preview08の原因や同じコードが実際に入っている証明ではない。旧媒体の診断アドレスは、対象版のリンクmapとの一致確認が必要。

## 5. Codex側の最初の到達点

1. この文書とmanifestを読み、ソース・原本・配布物・必要toolchainを一覧化する。
2. Preview08を4分割から復元し、サイズとSHA-256を照合して、変更前の基準媒体として固定する。
3. 元のPreview08作業場や54ファイルが見つかれば、build manifestとcore/hashを照合する。見つからない場合は、保存済みソースから作る版を**新しい再構成版**と識別し、どの差分が未復元かを記録する。
4. 対象版と環境を固定したうえで、起動から8→15、再起動から15→16を再現する。MAIN進行、旧bankのheld/closed/deferred/quiet、pending queue、load-stage、次sessionの初期化を対応させ、停止と長時間待機を区別する。
5. 修正後はnative→native、native→custom、custom→native、custom→custom、同曲再選択、Stop→再選択を確認し、選択から発音までの実測時間を残す。
6. SS原曲との同区間比較で音抜けを調べる。発音イベント、声部のdrop/steal、音量・音色、ループを分けて評価する。曲切替が直っただけで音質完了にしない。

この整理依頼時点ではCodex実行はまだ開始していない。先に提案した再構成作業も未着手で、現在の区切りは引継ぎ準備。次の実装開始時に担当・対象版を明確にする。

## 6. 続く目標と次回納品

- ミオ：共通方式で扱うデータがあるとの作業報告はあるが、現在の53項目への割当・追加枠統合と実再生は未完了。既存53件を保持したNo.54–60への低コスト追加案は系統別checkpointに保存されている。
- No.13：旧RR0／SS9の切替・解放待ちが残る。今回のcustom→custom停止と同一原因だとは決めない。
- F全曲：正式なPS/SS曲対応、14拒否の扱い、音質・ループ、SE／ボイス共存、場面遷移、資源寿命を詰める。詳細な技術結果は[MUSIC_STATUS](MUSIC_STATUS.md)。
- 本人の現行受取・試聴端末はAndroid。次回の成果は**CHDをZIPにまとめる**。容量制限で分割する場合もAndroidで展開できる分割ZIPとし、展開後のCHD hashを検証する。不要な結合notebookは付けない。
- 保存場所は自作ソース・manifest・検証記録がGitHub、原本・ゲーム由来素材・改修媒体は既存の非公開Drive。今回の既存分割CHDはそのまま保存し、リンクとmanifestで整理した。

引継ぎを終えたと判断する条件は、ソースの復元可能範囲、配布物の場所と識別、再現手順、未完了項目が次担当に伝わること。**不具合修正や全曲完成は今回の整理の完了条件とは別**。
