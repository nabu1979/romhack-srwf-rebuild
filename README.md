# スーパーロボット大戦F・F完結編（PS1）改修

**完結編の最新進捗（2026-11-05）：** 前版の曲・戦闘スキップは本人が正常動作を確認。未移植だったR1プロローグ早送りを追加し、BGM速度を保った最大6倍更新・解除・自然終了を確認した。起動EXE名を分け、DuckStationの識別名は完結編 `SRWFFMODEXE`、F本編 `SRWFMODEXE`。新識別名での通常起動と既存カード読込みも確認。[記録](docs/F_FINAL_PORT.md)。

完結編の最新試験版：[SRWFF_SS_PROLOGUE01_TRIAL01（Drive）](https://drive.google.com/drive/folders/1msj0aXvfCS2spe3ZA4NOSk2O736TPq3X)。4分割ZIPを同じフォルダーへ保存し`.zip.001`から展開（`.zip.001.zip`なら最後の`.zip`を削除）。通常DuckStation・8MiB・CPU100%。新CHDを通常起動する。ゲーム別カード設定の場合は完結編の既存カードを割り当て直す。初期検証に約1分以上。F完成版は変更していない。

**2026-11-03：本人指示でFはいったん完成。次の対象はPS版F完結編のSS版BGM移植と戦闘スキップ。** Fの基準は `7fe0f91`／MOVIE_SAVE01_TRIAL01。同じrepoで完結編の媒体・実装・配布を分ける。[完結編の進捗](docs/F_FINAL_PORT.md)。以下の「F完結編は後段／対象外」は過去の方針。

Fの完成基準版：[MOVIE_SAVE01_TRIAL01（Drive）](https://drive.google.com/drive/folders/1zU7eP2BrLUOwAe_GIJwlIgR48JetqtWI)。動画中の不要なBGM処理を休止し、ゲーム内カード保存中は最後の音を残さず無音化。保存後は通常速度で再開する。[原因と検証](docs/F_MOVIE_SAVE_20261102.md)／[配布情報](manifests/movie-save01-trial01-drive.json)。

PS1版『スーパーロボット大戦F』『スーパーロボット大戦F完結編』の戦闘操作を快適にする改修。主機能は**マップ上で戦闘結果を表示する戦闘スキップ**。併せて、セガサターン（SS）版BGMをPS1版ゲーム内で再生する技術を検証する。

本READMEは目的・機能要件・採否基準の入口。具体的な解析方法・設計・実装手順は担当エージェントが対象ゲームの実データと参照実装に基づいて決め、根拠と成果を本repoに記録する。

**次担当の入口：[Codex引継ぎ](docs/CODEX_HANDOFF.md)**。配布物、ソースの復元範囲、再現手順、未完了項目をまとめている。

**BGM素材の基準版：[REDESIGN05_TRIAL01（Drive）](https://drive.google.com/drive/folders/1Q-HtwdvwM7e8MzEnj9AC8JR0Y29QXxOn)**。54変換／6原版。元サウンドテスト53項目と追加No.54をSS化。No.12はPS「νガンダム」枠をSS「メインテーマ」へ置換する版差候補。[変更・検証範囲・残件](docs/F_REDESIGN05.md)／[識別情報](manifests/redesign05-trial01-drive.json)。全曲音質・全場面の完成ではない。

**素材の現行基準：[MUSIC57_TRIAL01（Drive）](https://drive.google.com/drive/folders/1TWY7hr6HX8RY_xyGedg0FBvxlHjWutoL)**。56独自BGMに、SS音声ID0x7f00のタイトル直前ファンファーレを追加。新No.57（068）。[対応根拠と検証](docs/F_TITLE_FANFARE_20261102.md)。本編未使用の旧No.57/58と使用未確認の旧No.56は本人指示で対象外。

**過去版：[MUSIC56_TRIAL02（Drive）](https://drive.google.com/drive/folders/1ZA8z9tUVSR6cqyhgji82cVMo7lc3ONMT)**。本人指示によりサウンドテストから未変換曲を外し、変換済み56項目を表示する。旧No.59は新No.56。[変更と確認](docs/F_SOUNDSELECT_FILTER_20261102.md)／[配布情報](manifests/music56-trial02-drive.json)。当時残っていたNo.60は後続のMUSIC57で対応済み。

**前試験版：[MUSIC56_TRIAL01（Drive）](https://drive.google.com/drive/folders/1EfTkJBvoAswoN-xJoQ4VZrhw0-Ag5KgW)**。06の実装に起動曲No.55と武器演出用No.59を追加した56変換／4原版。通常起動・曲切替・ゲーム内セーブからのマップ再開を有限確認。[対応根拠・残件](docs/F_EXTRA_CUES_20261102.md)／[実行記録](manifests/music56-runtime-20261102.json)。全項目対応の完了ではない。新CHDを通常起動し、旧版のステートは流用しない。

**BATTLE_SKIP06：[BATTLE_SKIP06_TRIAL01（Drive）](https://drive.google.com/drive/folders/1Uvtv6qRqOduaJZyywDTxnUfQsZUD2hyV)**。戦闘スキップの描画命令が後の武器一覧・文字表示を壊す問題を修正。結果表示のGPU領域を分離し、BGMの待機処理・顔対策・R1プロローグ早送り・54曲素材は維持する。[原因・検証・再生成](docs/F_BATTLE_SKIP06.md)／[残作業](docs/F_REMAINING_20261102.md)。通常DuckStation・8MiB・CPU100%。旧ステートではなく、新CHDを通常起動してゲーム内セーブから再開する。

**追加不具合への対応：[顔欠落の再現・修正候補](docs/F_PORTRAIT_20261101.md)／[場面切替のBGM早送り・待機](docs/F_TRANSITIONS_20261101.md)**。本人の2ステートから顔再利用時の描画サイズ破損を確認し、候補では同じ会話位置を正常表示。BATTLE_SKIP02へ統合し、通常起動・直接コンティニュー・1→2→3→4→停止→再開を確認。これは02時点の記録。現在の評価は[残作業](docs/F_REMAINING_20261102.md)を参照。

**現在の主作業：完結編へのSS版BGM移植と戦闘スキップ。** FはMOVIE_SAVE01を本人確認済みの完成基準として保持する。完結編の配布版はまだない。

## 対象・入力・現在地

- **改修対象**：PS1版『スーパーロボット大戦F』と『F完結編』。
- **楽曲の移植元**：各タイトルのSS版。完結編はDriveに追加されたSS Rev A (11M)を取得・識別済み。
- **入力媒体**：両タイトルのPS版・SS版を非公開で扱う。完結編の取得・識別結果は[入力manifest](manifests/final-inputs-20261103.json)を参照。
- **動作確認先**：通常のDuckStationで起動し、ゲームとして正常動作すること。SS曲移植の試験では、ユーザーの明示承認（2026-10-28、Slack1793161429.884039）により8MiB RAM設定を前提とする。独自ドライバ・演奏データを拡張RAMへ分離し、元の2MiB heap/stackとSPU512KiBの制約は維持する。エミュレータ本体の改造は行わない。拡張RAM検出・媒体検証に失敗した場合は原版EXEへ戻し、未確認の高位RAM hookを公開しない。ただし試用版の置換済み対象曲は無音になるため、原版の音まで復元するfallbackではない。
- **現在の対象**：本人の指示により『F完結編』。代表曲だけの完成を最終目標にしない。
- **Preview08引継ぎ時点の履歴（2026-10-31）**：7曲の試聴CHD Preview08を配布済み。本人のAndroidでは8→15、再起動後15→16の曲切替でフリーズが報告され、未変換→変換は遅いが再生、未変換同士は正常。音質は概ねSS版に近い一方、所々の音抜けの指摘がある。最新54ファイルのソース保存とPreview08の一致するbuild manifestは確認できていない。**保存済みソースと配布済み媒体を分けて**[Codex引継ぎ](docs/CODEX_HANDOFF.md)・[成果物manifest](manifests/codex-handoff-20261031.json)に整理した。65登録のモデル検証・51許可／14拒否は全曲音質完成数ではない。詳細は[現在地](docs/MUSIC_STATUS.md)。
- **その後の調査**：Preview08 とは別の 22 候補試聴版を再構成・配布し、本人のセーブデータと 38 候補の診断版を調査した。切替・音質・ゲーム速度は未解決。[復元・検証記録](docs/CODEX_RECOVERY_20261031.md)と [No.10 の librosa 比較 PoC](docs/LIBROSA_NO10_POC_20261031.md)を参照。
- **再設計開始時の優先事項（履歴）**：42候補版の長時間読込み・停止・処理落ち報告を受け、ミオ基準から[音楽ランタイムを再設計中](docs/F_RUNTIME_REDESIGN.md)。旧版coreのbyte一致復元と新コードの検証を進めている。安定版としての成立は未確認。
- **前段の試験版（履歴）**：[REDESIGN03_TRIAL01](manifests/redesign03-trial01-drive.json)。譜面処理をMAINへ移してCD読込み中の長い割込み遮断を減らした版。4分割ZIPをDriveへ配置済み。42変換曲・18原版項目、曲素材はREDESIGN02と同じ。通常設定で全60項目の連続到達と戦闘デモの進行を有限確認。10/20/37の音質・全戦闘・長時間確認は未完了。
- **最新の本人報告と作業（2026-11-01）**：REDESIGN02の無音・停止異音は本人が改善を確認。No.20の読込み停止とNo.10/20/37の音質を継続調査。CDセクタ不一致・再試行を確認し、譜面処理をMAINへ移すstage13を実装。通常設定で19→20の読込み約0.43秒、全60項目の連続到達と戦闘デモの進行を確認した。3曲の原本からの再変換は現行素材と一致。[残件・根拠・実装候補](docs/F_REMAINING_20261101.md)。
- **受入の境界**：v005/v006の代表戦闘では本人がボイス・SEとの共存を確認。v006/v007の差は本人には聴き分けられなかった。後続の試聴への肯定も、その試聴対象についての評価であり、全曲・全戦闘・完全再現の受入へ拡張しない。失われた未保存版の再構成は新しい版として識別し、旧版と同一とは扱わない。旧試験の根拠は[戦闘共存](docs/BATTLE_COHABITATION_TRIAL.md)・[音の検証](docs/MUSIC_TRIAL.md)・[変換精度](docs/TRIAL_FIDELITY_REVIEW.md)に残す。

## 確定要件：戦闘スキップ

戦闘開始直前の最終確認で**□ボタンを押すと、戦闘アニメーションへ遷移せずマップ上で結果を表示する**。通常の決定操作では従来の戦闘演出が再生される。

- **入力**：自機の移動前攻撃、移動後攻撃、敵からの攻撃に対する反撃の各確認経路に対応する。取消・再選択・連続戦闘でも、操作対象の戦闘を正しく選ぶ。
- **画面表示**：戦闘対象ユニットのHPゲージが変化し、ダメージ数字と命中・回避などの結果がマップ上で分かる。命中0、防御、撃破等も原作の結果に応じて扱う。
- **撃破**：HPが0になる場合は、マップ上の結果表示から原作の撃破・爆発・除去演出へ自然につながる。
- **処理結果**：原作の戦闘計算、反撃判定、HP・EN・弾数、撃破、経験値・資金、会話・イベント、シナリオ進行を維持する。戦闘結果の確定処理は一度実行する。
- **快適性**：戦闘アニメーション用の画面遷移・素材読込み・展開・待機を省略し、マップ上の結果表示と原作の後続処理に直結する。

### マップ兵器の部品・挙動の再利用

**実装の主要な足掛かりは、PS1版ゲーム内のマップ兵器が使う結果表示処理。** 『F』『F完結編』で対応する表示部品と実行経路を解析し、通常戦闘のスキップ表示にも活用する。

利用する対象は、HPゲージ・ダメージ数字等の描画部品だけでなく、**表示の開始、複数表示の順序と同期、タスクの完了待ち、マップへの復帰、撃破演出への接続**を含む。マップ兵器の全体処理は戦闘計算や実HPの書換えも担う場合があるため、原作の通常戦闘で算出した結果を表示側に渡し、原作の結果確定・撃破処理へ一回だけ接続する。

確認する観点：
1. 『F』『F完結編』のマップ兵器で使われるHPゲージ、数字、命中・回避等の表示資産と、その呼出経路。
2. 通常戦闘の計算済み結果と、表示対象の攻撃側／被攻撃側・戦闘前後HPを結び付ける経路。
3. 元の表示queue、task／callback、palette／VRAM等の所有期間と、表示完了から通常UIへの復帰。
4. HP0の結果表示から原作の撃破・爆発・後続イベントまでの連結。

### 先行作の実装資料

**『第3次』と『新』は、すでに戦闘スキップを実装した参照作品。** 次の実装・解析記録を読み、機能と処理の境界を『F』の実データへ対応付ける。

- **PS1『第3次』**：[戦闘スキップの完成CHD実装](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)／[MAPのゲージ・数字・命中0表示部品](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/display/README.md)／[MAP兵器の処理解析](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/linux-native/ps1-map-weapon-flow-20261020/REPORT.md)／[他タイトルへの移植時の確認事項](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/PORTING_PROCEDURE.md)。MAP_EFFの描画系とHP適用・結果確定の境界、queueの表示完了と描画資源の退役が参照点。
- **PS1『新』**：[戦闘スキップの機能要件・確認経路](https://github.com/nabu1979/romhack-srw-new/blob/main/requirements/CURRENT_SCOPE.md)／[先行作の活用と不足点の点検](https://github.com/nabu1979/romhack-srw-new/blob/main/docs/SKIP_REQUIREMENTS_REVIEW.md)／[HP0から撃破へつなぐ処理の比較](https://github.com/nabu1979/romhack-srw-new/blob/main/docs/LETHAL_HANDOFF_REFERENCE_COMPARISON.md)／[表示後の元結果確定・マップ復帰](https://github.com/nabu1979/romhack-srw-new/blob/main/docs/POSTCOMMIT_JOIN_PROGRESS.md)。元マップ兵器の表示部品、MISS等の視認性、元撃破処理への復帰が参照点。

先行作は**機能・処理構造の参照元**。『F』『F完結編』では固有のVM、呼出経路、素材、メモリ配置に合わせて実装する。

### 戦闘スキップの受入

DuckStation上の実ゲームで、移動前攻撃・移動後攻撃・反撃、通常戦闘とスキップ、命中・回避・命中0・防御・撃破、連続実行、戦闘結果の資源／報酬、後続のマップ操作・保存・再開を確認する。確認範囲と結果は実装・媒体整合の検証と区別して記録する。

## 実装目標：SS版BGMの全曲移植（まずF）

**SS版の音色・編曲・テンポ・ループをPS1版のゲーム内で再現する**ことを目的に、『F』シリーズ専用の楽曲コンバーターと、PS1標準CPU／SPU上で動作する**独自BGM再生ドライバ**を第一候補として試作する。**まず配置済みのSS版『F』で検証を開始し、SS版『F完結編』固有の入力データが必要と判明した際に追加する。** 試験曲はユーザー指定の**「正調 ミオのじょんがら節」**（提示番号32）。提示番号とゲーム内部IDは区別し、楽曲を同定してから変換する。実装担当が解析手法・データ形式を選び、DuckStation上のゲーム内で評価する。

楽曲再生の検証では、音の再現性、効果音・戦闘ボイスとの同時利用、画面遷移、ループ、処理負荷、SPUの発音枠・音源RAMとの整合を確認する。

**現在の目標と判定**

本人は代表曲で終えず全曲への展開を指示し（ChatGPT2026-10-28T11:02:42.851080Z）、当面は『F』のみと指定（Slack1793206097.636749）。全置換曲を既存サウンドテストで聴けることも指示している（Slack1793314485.886369）。したがって、**F全曲対応は実装目標であり、品質が完成したという意味ではない**。『F完結編』は後段として維持する。

- 共通変換・再生経路、正式曲対応、音色・編曲・テンポ・ループ、ボイス／SE共存、画面遷移・負荷を確認し、有限試験と全曲の完了を区別する。
- 技術的な不成立・重大な制約が判明した場合は、その具体的根拠と代案を報告して本人の判断を求める。独断で全曲目標を取り消さない。確定済みの戦闘スキップ要件は維持する。

## ローカル生成・適用

所有するPS/SS両原本から、本人環境のAndroid Colab等で生成する。配布対象は自作ソース・設定・検証記録で、原本を上書きしない。[従来のローカル生成手順](docs/LOCAL_BUILD.md)はv007代表曲の履歴であり、現在の全曲対応済み入口ではない。後続は固定チェックポイントから復元し、承認された入力・ツールを別途配置する。

- [再構成チェックポイント33](https://github.com/nabu1979/romhack-srwf-rebuild/tree/72fb1b91eae322e7c5de8de0368c6cb627a52c9d/private/astra_f_common_reconstruction_checkpoint33)
- [ネイティブ再構成チェックポイント106](https://github.com/nabu1979/romhack-srwf-rebuild/tree/a70516b3c27591ac50bb6a2543201ae211595be8/private/astra_native_reconstruction_checkpoint106)
- [系統別の検証・未接続ヘルパー・復元範囲](private/astra_family_technical_checkpoint/README.md)
- [DSP2診断・時計scout v3/v4・容量監査の固定記録](private/astra_effect_clock_checkpoint/README.md)
- [固定1760・RR0媒体01–05の有限寿命／復元可能source記録](private/astra_fixed1760_rr0_checkpoint/README.md)

進捗・未完了事項の正本は[音楽移植の現在地](docs/MUSIC_STATUS.md)。各チェックポイントの現在地は保存時点の証拠として保持する。

## サウンドテスト

既存のオプション「サウンドテスト」53項目もゲーム本編と同じBGM置換経路で聴けること。曲関係の予定作業を先に進め、その後、全置換曲をここで確認できるようにする（Slack1793314485.886369／1793315291.361839）。別の再生方式を追加する要件ではない。

一覧外の非空データ7件も、**低コストで実現できる範囲で**追加する指示を受けている（Slack1793321412.688209）。既存53件を保持してNo.54–60へ追加するテーブル拡張案・構造テストを用意した段階で、媒体統合・ゲーム内確認はまだ。曲名・用途が未同定のデータは数値IDで区別し、大きな追加改修が必要なら採否を確認する。

## 成果・記録

- GitHub：自作コンバーター、ドライバ、パッチ／ビルドコード、解析結果、試験・配布手順、ハッシュと受入記録。
- 非公開Google Drive：原本イメージ、抽出素材、改修媒体等のゲーム由来データと成果物。
- 原本・試作・検証版・ユーザー受入版を版とハッシュで識別し、再現可能な状態を残す。
- 次回の本人向け納品はCHDをZIP化し、容量制限で分割する場合もAndroidで展開できる分割ZIPにする。既存Preview08の生分割CHDは保存済みの基準媒体として保持する。


