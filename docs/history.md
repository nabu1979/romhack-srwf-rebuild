# 履歴

この文書は過去の試験版と方針変更の入口である。現在の状態は[README](../README.md)を正本とする。配布媒体の場所・URL・Drive IDはrepoに記載しない。

## 方針の変遷

- 当初はF本編のSS版BGM全曲移植を優先し、F完結編は後段だった。
- 2026-11-03、本人がFをいったん完成とし、主対象をF完結編のSS版BGM移植と戦闘スキップへ移した。
- その後、完結編でも62曲素材、戦闘スキップ、顔画像対策、R1プロローグ早送り、DuckStation識別名分離まで進んだ。「完結編の配布版はまだない」は当時の記録であり、現在は試験版`SRWFF_SS_PROLOGUE01_TRIAL01`がある。

## F完結編の試験版

| 版 | 内容 | 記録 |
|---|---|---|
| `SRWFF_SS_BATTLE_SKIP01_TRIAL01` | 62曲素材と戦闘スキップ。本人が曲と戦闘スキップの正常動作を確認 | [F完結編移植記録](F_FINAL_PORT.md)／[識別情報](../manifests/final-battle-skip01-trial01-drive.json) |
| `SRWFF_SS_PROLOGUE01_TRIAL01` | R1プロローグ早送りと識別名`SRWFFMODEXE`を追加。本人が早送り動作を確認 | [F完結編移植記録](F_FINAL_PORT.md)／[識別情報](../manifests/final-prologue01-trial01-drive.json) |

## F本編の主な試験版

| 版 | 位置づけ | 記録 |
|---|---|---|
| Preview08 | 7曲試聴版。曲切替フリーズと音抜けの本人報告がある | [Codex引継ぎ](CODEX_HANDOFF.md)／[識別情報](../manifests/codex-handoff-20261031.json) |
| `REDESIGN03_TRIAL01` | 譜面処理をMAINへ移した42変換曲版 | [識別情報](../manifests/redesign03-trial01-drive.json) |
| `BATTLE_SKIP06_TRIAL01` | 戦闘スキップ表示のGPU packetを分離 | [記録](F_BATTLE_SKIP06.md)／[識別情報](../manifests/battle-skip06-trial01-drive.json) |
| `REDESIGN05_TRIAL01` | 54変換／6原版のBGM素材基準 | [記録](F_REDESIGN05.md)／[識別情報](../manifests/redesign05-trial01-drive.json) |
| `MUSIC56_TRIAL01` | 起動曲と武器演出用項目を追加した56変換版 | [記録](F_EXTRA_CUES_20261102.md) |
| `MUSIC56_TRIAL02` | サウンドテストを変換済み56項目へ整理 | [記録](F_SOUNDSELECT_FILTER_20261102.md)／[識別情報](../manifests/music56-trial02-drive.json) |
| `MUSIC57_TRIAL01` | タイトル直前ファンファーレを追加した素材基準 | [記録](F_TITLE_FANFARE_20261102.md)／[識別情報](../manifests/music57-trial01-drive.json) |
| `MOVIE_SAVE01_TRIAL01` | F完成基準。動画中のBGM休止とカード保存中の無音化 | [記録](F_MOVIE_SAVE_20261102.md)／[識別情報](../manifests/movie-save01-trial01-drive.json) |

## Preview08前後の調査

- Preview08は7曲の試聴CHDで、Androidでは8→15、再起動後15→16の曲切替フリーズが報告された。未変換→変換は遅いが再生し、未変換同士は正常だった。
- 音質は概ねSS版に近い一方、所々の音抜けが指摘された。65登録のモデル検証、51許可／14拒否は全曲音質完成数ではない。
- その後、22候補試聴版、38候補診断版、42候補版の読込み・停止・処理落ち調査を経て、音楽ランタイムを再設計した。
- 詳細は[復元・検証記録](CODEX_RECOVERY_20261031.md)、[No.10のlibrosa比較PoC](LIBROSA_NO10_POC_20261031.md)、[音楽ランタイム再設計](F_RUNTIME_REDESIGN.md)を参照する。

## 方式転換：旧方式からストリーミング再生方式へ（2026-12）

- 旧方式は、SS版BGMをコンバートしPS独自ドライバで再生する方式だった。F本編は `MOVIE_SAVE01_TRIAL01`、完結編は `SRWFF_SS_PROLOGUE01_TRIAL01` を凍結基準として残す。旧方式ソースは凍結参照として保持し、新方式のビルド経路からは切り離した。削除はしていない。
- 2026-12-12、曲の再現性向上のため根本から見直し、ストリーミング再生方式（SS版実出力の44.1kHzステレオSPU ADPCM化＋拡張RAMバッファによるSPU 2chストリーミング再生）へ転換した。完結編を優先し、62枠全曲展開、SS／PS切替、短フェードアウト、□戦闘スキップ・○早送り・×戦闘アニメーション終了・R1プロローグ早送りを実装した。経緯と検証は[設計・検証記録](STREAMING_PLAYBACK.md)§1〜§58に残す。
- 曲再生の安定性は場面ごとに症状が移り、最終的には再同期判定を時間の進み方に依存しない証拠ベースへ置き換えた（TRIAL69、記録§58）。
- 2026-12-20、本人がTRIAL69を試し、完結編はこれで完了と判定した。現行方式を正式採用して `main` へ統合し、次に改造後の完結編の仕様でF本編を改造することになった。
- F本編は同じ仕様で改造した（56曲、サウンドテスト57項目、旧機能・○早送り・×終了の接続）。経緯と検証は[F本編移植記録](F_STREAMING_PORT.md)に残す。
- Fの曲3（archive 46、オプションBGMと同一曲）で、決まった箇所がダブって聞こえる症状が本人環境でのみ出た。素材・変換・配置は原因ではなく、再生中slotがリング1周先の音で上書きされる形だった。TRIAL06のtick guardは間隔推定をhit自体から測る自己参照構造のため本人環境では効かず、再生位置を無音センサーvoiceの読み戻しで取る方式へ置き換えた（TRIAL09）。
- 2026-12-20、本人がF TRIAL09を試して曲3の正常再生を確認し、Fも完成と判定した。`route-a-f` を `main` へ統合した。両作とも現行方式で完成している。記録に残る未確認項目は未確認のままである。

## 受入の境界

- 代表戦闘や試聴への肯定は、その対象についての評価であり、全曲・全戦闘・完全再現の受入へ拡張しない。
- 失われた未保存版の再構成は新しい版として識別し、旧版と同一とは扱わない。
- 旧試験の根拠は[戦闘共存](BATTLE_COHABITATION_TRIAL.md)、[音の検証](MUSIC_TRIAL.md)、[変換精度](TRIAL_FIDELITY_REVIEW.md)に残す。

## 旧方式の要件・実行条件（当時の記録）

以下は旧方式（SS版コンバート→PS独自ドライバで再生）当時にREADMEへ置かれていた要件・実行条件と、復元入口の一覧である。現行方式の仕様ではない。2026-12-20のrepo整理でREADMEから移した。

### SS版BGM移植

SS版の音色・編曲・テンポ・ループをPS1版ゲーム内で再現する。独自BGM再生ドライバと共通コンバーターを用い、効果音・戦闘ボイスとの共存、画面遷移、ループ、処理負荷、SPU発音枠・音源RAMとの整合を確認する。

- Fは完成基準として凍結し、F完結編を現在の主対象とする。
- 代表曲だけで終えず、対象曲の対応、未対応cueの用途、音質と安定性を分けて記録する。
- 既存サウンドテストでも置換曲を確認できるようにする。別の再生方式を追加する要件ではない。
- 技術的な不成立や重大な制約が判明した場合は、根拠と代案を示して本人の判断を求める。

### 実行条件

- 通常のDuckStationで起動し、ゲームとして正常動作すること。エミュレータ本体は改造しない。
- SS曲移植の試験では8MiB RAM設定、CPU100%を前提とする。独自ドライバ・演奏データを拡張RAMへ分離し、元の2MiB heap/stackとSPU 512KiBの制約は維持する。
- 拡張RAM検出・媒体検証に失敗した場合は原版EXEへ戻し、未確認の高位RAM hookを公開しない。ただし置換済み対象曲が無音になる場合があり、原版の音まで復元するfallbackではない。
- 新媒体は通常起動し、旧版のステートを流用しない。ゲーム別カード設定では、対象タイトルの既存カードを割り当て直す。

## ローカル生成

所有するPS／SS両原本から、本人環境で生成する。原本を上書きしない。従来の代表曲向け入口は[ローカル生成手順](LOCAL_BUILD.md)と[Colabノートブック](../notebooks/SRWF_local_build.ipynb)にあるが、現在の全曲対応済み入口ではない。後続作業は固定チェックポイントから復元し、承認された入力・ツールをGit外へ配置する。

主な復元入口：

- [共通再構成チェックポイント33](../checkpoints/astra_f_common_reconstruction_checkpoint33/)
- [ネイティブ再構成チェックポイント106](../checkpoints/astra_native_reconstruction_checkpoint106/)
- [系統別の検証・未接続ヘルパー・復元範囲](../checkpoints/astra_family_technical_checkpoint/README.md)
- [DSP2診断・時計scout・容量監査の固定記録](../checkpoints/astra_effect_clock_checkpoint/README.md)
- [固定1760・RR0媒体01–05の有限寿命／復元可能source記録](../checkpoints/astra_fixed1760_rr0_checkpoint/README.md)

