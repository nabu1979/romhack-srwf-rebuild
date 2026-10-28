# SS BGM試験の現在地

確認日：2026-10-28。v006の代表戦闘（ミオ曲＋マジンガーZ／甲児／ロケットパンチ、native残響近似）をユーザーが「完全に成立している」と確認（Slack1793182122.543909）。[正本manifest](../manifests/music-trial.json)が現行状態。以下の段階別解析記録にある「未確認」「次の試験」は当時の範囲を示し、現在の代表試験結果を取り消すものではない。全曲・F完結編・SS完全再現の受入は別。

## 現在の次工程

v007の比較ではユーザーがv006との差を聴き分けられなかったと報告（Slack1793190895.284179）。改善・悪化や戦闘全条件の成功を推測せず、コード上の書込み削減とは別に記録する。この一点の反復試聴は終了し、[全65レコードの制約調査とPS対応候補の正しい解析](CATALOG_READINESS.md)を進める。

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

指定は「正調 ミオのじょんがら節」、提示番号32。archive ordinal、bank、bank内songを別々に扱う。**曲名とSS archive record31の対応をユーザー試聴で確認済み**（Slack1793151573.089169、同thread1793149525.689599）。bank内song=0。32→31/32の決め打ちは禁止。文字列検索不一致は曲が存在しない証拠ではない（独自符号化・圧縮・画像の可能性）。原版の曲名付き選択とロード先、または確実な曲名付き参照と音符/試聴の対応を確立してmanifestのidentityを更新するまで、対象曲変換成功と称さない。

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

## 現在の独立試作と容量制約

[PS1音声境界](PS1_SOUND_CONTRACT.md)にBGM固有呼出の静的根拠を集約。[Cコア](../driver/README.md)は所有voice・世代・tempo/loopのhost試験に加え、native SPU接続と限定媒体patchを実装済み。既存ZigでMIPS-I R3000 little-endian objectを生成し、外部未解決symbolなしを確認したが、命令実行・負荷の検証ではない。

SSレコード31を候補として、原本PCMとnote/tempoを使う25秒の**同定専用近似preview**を作成。ADSR/DSP等を近似しており、原版SCSP再現やPS1移植の成果ではない。ユーザーがこのpreviewの旋律を指定曲として確認したため、同定を確定。音質再現性の承認ではない。PS版との8音断片比較は候補抽出に使い、曲名の証明にしていない。

同候補の12ループはいずれもPS1の28sample単位へそのまま合わせられない。単純変換見積103,328Bに対し、無音追加・pitch変更なく周期を反復展開する厳密な案は498,384B（capture領域を除く残り21,808B）となり、SE/reverb共存には厳しい。

代案 `spu_loop_resample.py` は原本周期を28の倍数へ一様リサンプルし、SPU pitchへ逆の時間補償を組み込む。候補の計画値は103,536B、1,712音のroot pitchが全て範囲内、pitch register丸め誤差の最大絶対値1.882cent。ユーザー同定後に実PCM21サンプルを変換し、103,536BのADPCMを非公開領域へ生成。1,712音のevent順序、12loopの反復decode一致、9oneshotの終端無音、全出力hashを検証済み。 音色補間・ADPCM・SPU Gaussian、bend/LFO・ADSR/DSP・実聴品質を検証するまで採用確定としない。音質を犠牲にして「再現済み」とは扱わない。

自作 `spu_adpcm.py` はcodecと予算上限付きloop planner。syntheticでnibble順、飽和、無音、sine、impulse、loop位相、predictor履歴、境界・予算拒否を検査。原PCM同一ではなく非可逆圧縮である。`trial_identity.py` は曲名・明示record・bank内song・archive SHA・正の識別根拠を必須とし、番号32からのfallbackを持たない。

追加チェック：
```sh
python -Werror::ResourceWarning -m unittest discover -s tools -p 'test*.py' -v
python tools/ps1_analysis_tests.py
# Cコアのbuild/testはdriver/README.md
```
54件のunit test、5件のPS1SEQ synthetic、Cコアhost試験は成功。SS全65件とPS1 F60/F完結編76件の構造解析成功とは区別する。ゲーム内の受入項目は依然未実行。変換器 `ss_convert_trial.py` は同定gateを通し、元control/ADSR/DSP情報を捨てずに未対応事項として保持する。

## ゲーム統合前のscore・所有境界

`compact_trial_score.py` は展開済み音符のdurationと全controller/program/bend、tempoを順序付きの独自streamへ格納する。試験曲は17,486B・1,997イベントとなり、全イベントのencode/decode一致を確認。元duration-extension/reference/restは既に反映済みの時刻とdurationへ正規化する。ループ開始/終了はheaderへ保持するが、これは**transport検証であってループ再生の実装・成功ではない**。展開固定表82KB案は採用しない。

原本の次のSE bank bufferは0x801ac000、BGM基点0x801a0000から48KiB先。ディスク上の全BGMサイズをRAM容量と誤認しない。全寿命排他は未実測で、最終配置にはcode・state・VHを含む境界検査が必要。

`trial_voice_audit.py` で最初の1周のgate区間を照合すると、同program/keyの重複99組はすべて別channel、bend33件に別channelの同program発音が存在する。元APIのprogram単位KeyOff/bendをそのまま流用せず、実使用26組の(source program, channel)を別VAB programへ分離する設計が必要。release tail・同tick厳密順序・周回carryはこの検査の範囲外。

原本SEQ再生を使う方式へ変更したのではない。独自schedulerを、原本の正規VAB/SEQ所有context・voice allocatorと接続する候補を調査している。元の全voice停止・Stop直後の再発音・未確認RAMへのhookは有効化していない。詳細は[PS1音声境界](PS1_SOUND_CONTRACT.md)。

## 変換済み音源の試聴

`ss_adpcm_audition.py` による60秒のhost試聴を生成。以前の同定previewではなく、変換済みPS1 ADPCM 21音源をdecodeして使用する。現時点のvelocity/TL・live音量/pan/bend・CC1と近似LFO、参照モデルのenvelopeを反映。44.935秒で8.713秒地点へ周回する。これは**ゲーム録音ではなく、SPU ADSRの実再生でもない**。DSP/reverb、SPU Gaussian補間、24voice制限/stealingは未反映。peak正規化と末尾1秒fadeを加えた。聴感判断とゲーム内受入は別に扱う。

独自stream schedulerはhostで実曲2周のnote/control/carryを検証。新規voice-shadow adapterもfake RAM上の所有権・世代・範囲検査までで、ゲームhookはまだ無い。原本側の呼出契約と未実測事項はPS1音声境界、SS2.20のcontrol・envelope制約は[SS音源の意味](SS_SOUND_SEMANTICS.md)を参照。

### 試聴評価と次の判断

ユーザー評価（Slack1793154769.063599、2026-10-28）：「かなり良いけど、聞こえ方は相当違うね」。旋律の同定に続く肯定的評価だが、**音質再現の受入ではない**。現在の実装方針を設計チャットへ引き継ぎ、作業は継続する指示。次は同一rendererで原PCMと変換ADPCMを比較しcodec差を分離したうえで、control/envelope/LFO・routing・DSP・補間・発音枠の未再現と実装誤りを区別する。原因未確定のまま残響だけの問題と断定せず、試験媒体を急いで完成扱いにしない。

同じユーザーの補足（Slack1793154875.511429）：「全く別の曲になってるPS1版より遥かに良いんだけどね。並べて聴くから違いが気になるよね」。方向性への肯定と原版との差への指摘を両方保持する。方針の棄却・ゲーム内音質の受入と読み替えない。

試聴差の切り分け・補間修正・DSP未再現の根拠は[試聴差分監査](SS_AUDITION_GAP_AUDIT.md)に集約。原PCM対比は同一host合成条件の比較であり、原版実機の再現性を証明するものではない。

承認済み固定版の headless SSF core で原本の68Kドライバー・音源・DSPを動かした60秒の隔離参照音を生成。開始前にCOEF64語・MADRS32語・MPRO512語が原本と完全一致し、再生中のDSP出力も確認。これは完全なゲーム状態やPS1変換後の再生確認ではない。[原版参照の契約](SS_SOURCE_REFERENCE_CONTRACT.md)を参照。

原版音声コアとの照合で、従来host試聴の遅いattack初期音量とkey-rate計算に差を確認した。`ss_envelope_plan.py` の従来MAME参照近似は原版コア一致の根拠にせず、既存SPU ADSR fitも暫定扱いとする。現在は同一原版コアで定量比較して修正中。完成・ゲーム内受入の状態は変更しない。

## 補正版の比較試聴（ゲーム外）

`ss_native_model_audition.py` は変換済みADPCMを使った別の診断版。原版コアに対応するEG曲線とkey-rate、TL/pan、定常88サンプルの整数テンポを反映した。代表音の合成定数波probeでは新EGの誤差RMS0.118 PCM（旧近似3205）、timer周期は2,496区間で一致。これは全音色・実機SPUの検証ではない。

`ss_audition_pair.py` は原版ドライバー参照と補正版を共通gain・共通末尾fadeで比較用2本にする。個別正規化・time warpなし。DSP戻り音、発音枠の制限、正確なLFO位相、実SPU ADSR等は未対応のまま。以前に配信した音声は変更せず、補正版はユーザーが肯定的に評価した（Slack1793158363.497709）。ゲーム内受入とは区別する。原版コアの出力段の既存飽和は保持するが、比較用gainで新しいclippingは生じない。

PS1側の次の限定試験は、[native SPU envelope の近似境界](PS1_ENVELOPE_FEASIBILITY.md)と[共用reverbの接続・安全条件](PS1_EFFECT_FEASIBILITY.md)に基づく。まず元のprofileを維持した単一所有voiceの再生・停止・他のvoiceの保全を確認し、その後に曲全体・SE/voice共存へ進む。host試聴の改善を実機SPUの成功と読み替えない。

曲全体のnative接続・host試験・MIPSリンク・承認済み8MiB常駐配置は[統合境界](PS1_NATIVE_TRIAL.md)を参照。タイトル論理ID49→archive entry45だけを差し替えた試用媒体を生成。4分割をDriveから再取得し、ZIP CRCと内側CHD SHA256まで一致確認した。起動・実音・負荷・SE/voice共存はユーザーの実ゲーム確認待ち。

初発音を確認した試用版はv003。v001のBIOS読込み単位違反とv002のEXE内BGM索引不一致を[原因別に検証・修正](TITLE_TRIAL_DIAGNOSIS.md)。v003の媒体・配布整合とnative音源ロード/最初のKeyOn命令モデルは検証済みだが、v003の実ゲーム初発音は後述のユーザー報告で確認済み。

## v003の初発音と残る音域／パート欠落感

ユーザー報告（同thread `1793149525.689599`）：
- Slack `1793167000.502429`：今度は鳴った。同じ曲だが一部が欠損して聞こえる。
- Slack `1793167106.409499`：特定箇所ではなく、全体的に鳴らない音域のように感じる。

これは初発音の確認であり、音質・全曲移植・SE/ボイス共存の合格ではない。v003を保持し、録音と新stateのvoice/EG、dropped/stolen、clockを照合する。ハードウェア差と決めつけない。

`tools/verify_psf_all_tones.py` では初周1712音を網羅する185種類のprogram/channel/key/sampleを、実際の原作KeyOn命令＋現行allocator observerで検査。全件が単一voiceを返し、実際のshadow sample先頭は期待値と一致した。原作ロード段階のCD/SPU I/Oはstubで、重なり・実SPU出音・音量を証明する検査ではない。

別途原作命令を確認し、KeyOnはpending KOFをpending KONで除去するため、stop→同voice再発音を一般的に潰す競合は認めない。custom stopはEG値を維持し、原allocatorの即free条件はstate0かつEG0。同一60Hz dispatch内にon/offが収まる短音は消え得るが、今回の初周では0件、2周目ではprogram4の2件であり、全体的欠落の説明としては不足する。

## v003録音の対照比較

ユーザー提供の51.27秒動画（Slack `F0CCQ46P59U`）から44.1kHz mono AAC音声をPCMへ抽出。タイトル画面を画像でも確認。変換host試聴、同じSS原driverのfull出力、およびDSP returnだけmuteしたdry出力を比較した。[比較metadata](../manifests/title-audio-comparison.json)／再現script `tools/compare_title_audio.py`。音声・映像bytesはprivateのみ。

7帯域55–5513Hzの**合計エネルギーに対する帯域構成比**を比較し、帯域ごとのゲイン補正は行っていない。下記は絶対音量差ではない。

|録音との差（dB）|440–880Hz|880–1760Hz|1760–3520Hz|
|---|---:|---:|---:|
|SS原driver fullに対して|−6.16|−5.45|−4.14|
|SS原driver dryに対して|−0.62|−0.20|−0.60|
|変換host試聴に対して|−0.42|−0.04|−0.07|

原版との差の主な説明は、現行ドライバで未実装のDSP戻り成分であることを対照が支持する。**録音から全note／楽器が完全と証明したわけではない。** 包絡変化cosineはhost0.738、原版full0.514。最良affine合わせは参照時刻≒録音時刻×0.996＋0.4秒、早期／後期の独立shift fitにも約0.38%の緩いdriftがある。AAC/mono録音、参照の近似、60Hz仮定を含むため、テンポ完全一致・ハード由来と断定しない。

再生中stateのdrop/steal/EGとnative reverb depth/EONを確認した（下記）。[既存効果監査](PS1_EFFECT_FEASIBILITY.md)の最小候補は、元profile/depth/work領域を変えず、所有する試験BGM toneのnative EONだけを使う比較。ただしdepth0では無効で、二値sendはSSの3段階sendとfx2そのものを再現しない。SE/ボイスの共有回路を勝手に変更せず、残響比較は下記の発音枠欠陥を修正した後に分離して扱う。

## v004: 単発音の無音ループと発音枠占有を修正

ユーザー提供の再生state（Slack1793170919.360289、SRWFMODEXE_1.sav、SHA256 `c8eb8c87bd0aec23a9e603b42409b958a8c154ded25d346128ab87c678470d80`）を解析。21hookとVB全体がv003に一致。予定gate11に対し有効voice7、3音は発音118–141ms後でgateが44–67ms残るのに再割当済みだった。累積stolen1828は自然退役も含むため欠損音数とは解釈しない。

**直接確認した欠陥**：one-shot末尾がflag7（end/repeat/loop-start）の無音blockで、鳴り終わってもEGと発音枠を保持した。終端addressに12voiceあり、EG>0は11voice（残る1voiceはEG0/Offなので除外）。原作allocator実命令の対照で、active voice13と無音release voice2だけを候補にするとactive13を奪う。release2のEGだけ0にするとfree2を選択する。priority変更ではなく、単発音を自然停止させる最小修正を選ぶ。

[DuckStation SPU実装](https://github.com/stenzek/duckstation/blob/master/src/core/spu.cpp)のSampleVoice/ForceOffでは、通常ADPCMのendかつ非repeatでEG0/Offになる。v004では**9サンプルの終端flag7→1だけ**変更。全decoded PCM一致、forward-loop音色、VH、score、resident code、priority、reverb profile/depth/EONは不変。新規変換も`encode_oneshot`を修正し、既存変換物用`retire_oneshot_tails.py`は全sample hash・geometry・末尾構造を照合してから9byteだけを変更する。

検証：Python85件pass（1skip）、実媒体CHD検証・再抽出raw全一致・抽出21hook/13faultcases、全PCM一致、同voice再割当後の旧gate-offが世代照合で拒否され他音のrecord/shadow/KON/KOFを変更しないC検査（ASAN/UBSAN、LSanは環境制約で無効）。原作allocator検査は実命令モデルであり、修正版の実SPU出音を実行した証拠ではない。

再現：`python tools/verify_psf_allocator_tails.py --ram <private playing RAM>`。修正metadataは[one-shot修正](../manifests/oneshot-retirement.json)。v004は8MiB・CHDからcold boot、旧stateを読まずタイトル曲を比較する。v003は保全。実ゲーム改善、全曲展開、SE/voice共存の受入は未確認。残響差も今回の修正では解消しない。
