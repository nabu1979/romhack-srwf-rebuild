# ストリーミング再生方式 F本編移植 ビルダー対応・2曲PoC・56曲統合（2026-12-20）

[F_STREAMING_SURVEY.md](F_STREAMING_SURVEY.md) の作業順序2〜4入口。
仕様は完結編現行仕様そのまま（[STREAMING_PLAYBACK.md](STREAMING_PLAYBACK.md)
§58まで、TRIAL69）。前提はDuckStation、RAM 16MB、CD Read/Seek
Maximum、Preload ON。配布しない。原作binary・配布場所はrepoに
書かない。凍結基準 `MOVIE_SAVE01_TRIAL01` は未変更（所在未確認の
まま）。タイトルメニュー×→PRESS STARTは実装しない。

タイトルファンファーレ（archive 68）は原作再生のままが仕様であり、
未対応・未確定ではない。理由はタイミング：タイトル直前に鳴り、
その時点ではメモリーカードをロードしておらず保存済みSS設定が
反映されておらず、タイトルからオプションに入ってSSへ変えても
ファンファーレは既に過ぎている。SS設定が効いた状態で通る経路が
ないためSS化しても鳴る機会がなく、結果として完結編と同じ原作
再生になる（2026-12-20本人決定・訂正、[F_STREAMING_SURVEY.md](F_STREAMING_SURVEY.md) §3）。

## 段階分け

- 第1段階（本記録）：ビルダー3点のF対応、2曲PoC、56曲コンテナ
  統合。hookはコア音声集合36件のみ。
- 旧機能（□戦闘スキップ＋表示、R1プロローグ、顔画像guard）、
  ○早送り・×戦闘アニメーション終了、サウンドテスト57項目は
  次段階。residentの機能コード（`route_a_features.c`、ボイス
  戦闘窓）は完結編アドレス・完結編VM operand値のままであり、
  Fではhookを接続していない（ビルダーが拒否する）。検証を
  薄くしないため一気に詰め込んでいない。

## ビルダーF対応

- `tools/route_a_targets.py` 新設。対象定義の正本：アドレス、
  hook点とpreimage、媒体幾何、EXE／アーカイブ同一性。Fアドレスは
  [manifests/route-a-f-addresses-20261220.json](../manifests/route-a-f-addresses-20261220.json)
  から読む。residentビルダーは生成configと並べて
  `route_a_addresses.h`（`RA_ADDR_*`）を出し、resident C/asmは
  それを参照する。完結編が既定で、hook集合49件は従来と同一で
  あることを照合済み。完結編resident/bootの再ビルドも成功。
- Volume／Stop／Close呼出し点（各5／3／3件）はアドレス特定記録で
  未確定だったため、完結編サイトとの正規化命令文脈照合で特定
  した（候補中の一致は40/40が大半、最小36/40で一意）。F
  Volume `80054184, 800545c0, 80054af4, 80054bd0, 80054dc8`、
  Stop `80054190, 800545cc, 80054dd4`、
  Close `8005419c, 800545d8, 80054de0`。全hookのpreimageを
  F EXE実物で検証し、不一致0件。
- residentビルダー `--target f`：F形式BGMアーカイブ
  （開始／終了対80組、表640byte）からのSEQ抽出に対応。
  56曲設定表はFのSEQから生成し、archive 16（同サイズで内容
  相違）と33（F 5,204byte／完結編16,108byte）の差異を含む。
  56曲のSEQ size+FNV-1a衝突0件、RAS2素材は完結編生成済みの
  56曲分86,688セクタを流用（調査記録の見込みと一致）。
- bootビルダー `--target f`：loader契約はF原形をそのまま使う
  （entry・size・SetMem patchともF値で、preserved-native方針と
  両立した）。コア36 hook＋自動SetMem patchで上限40以内。
  起動名は `SRWFMOD.EXE`（識別名 `SRWFMODEXE`）。
- 媒体組立 `--target f`：挿入214,264、NULL.DA 214,564、
  SYSTEM.CNF `SLPS_017.27`→`SRWFMOD.EXE`。静的再読検査付き。
- 戦闘スキップ表示素材はF未移植のため、Fではビルダーが拒否
  する。ボイス停止のCDコマンド送信先はF未特定のため無効化
  （0）してあり、○/×接続時に特定する。EON/NON shadowは候補
  値のまま（位置対応）。MERGE範囲などボイス戦闘窓の判定値は
  完結編のままで、hook未接続のため休止している。

## 2曲PoC媒体と検証

PoC媒体 `ROUTE_A_F_POC2`（private作業領域のみ）：タイトル曲
archive 45／SS record 49と、サウンドテストNo.5 archive 0／
record 0の2曲。bin 545,638,128byte、SHA-256
`fdbaf5d6af1357bce8687e028a74d35a18c2e2fd825a5760a58b976c9b7a501a`、
CHD 336,799,798byte、SHA-256
`926cc8300f3e02ec029752ff28c111ba2b04a2e63e9eed260a93389d959140d0`
（chdman verify成功、総241,075セクタ、diag `0x80210e18`）。

検証はWine DuckStation、RAM16、CD Maximum、Preload ON。
capture解析は無音窓・1.3003秒repeat・diag
（UNDERRUNS／CD_ERRORS等）で見た。1経路1回では渡していない。

- run1（PS保存カード、操作タイミング探索）：起動・タイトル到達、
  INIT=1、名前注入 `NAME_INJECT=0xb01`（ID 11）、
  TARGET_PLAYS=1、REFILLS>0、UNDERRUNS=0、CD_ERRORS=0。
- run2（PS保存カード）：オプション「サウンド」表示と切替
  （SS→PS）、サウンドテストNo.1到達。diag同上、エラー0。
  このカードでは初期表示がSSだった（保存SYSのbit4=0を反映。
  カード名のPS/SSと中身の対応は未確認）。
- run3（カードなし）：既定PS表示を確認。SSへ切替で再要求が
  走りタイトル曲がSS再生、サウンドテストNo.1（タイトル曲と
  同一cue）再生、停止ボタンでフェードアウト後に無音
  （capture無音窓183.8〜214.8秒＝停止区間）、再再生、
  オプションへ戻ってPSへ切替、サウンドテストPS再生、
  タイトルへ往復。UNDERRUNS=0、CD_ERRORS=0、repeatなし。
  無音窓は遷移・停止区間のみ。
- run4（SS保存カード）：保存SSがタイトルで反映されSS再生
  （起動時SYS読込み diag[242]=1、load rc `0x6006`、
  expand rc `0x6004`、設定フラグ `0x1c1` bit4=0）、
  オプションSS表示、サウンドテストNo.5（archive 0）選択・
  SS再生・停止（無音窓254.9〜288.3秒）・再再生、タイトル
  往復。TARGET_PLAYS=4、CD_BEGINS=4、UNDERRUNS=0、
  CD_ERRORS=0、repeatなし。選曲維持diag[236]=5。

順序の確認：保存SSでも、SYS反映はタイトルBGM再生中の
resident読込み（diag[242]）で行われ、ファンファーレは
タイトル直前＝その読み込みより前に鳴る。実測でもこの順序と
矛盾する結果は出ていない（ファンファーレ自体の音源判定は
captureの初期無音窓の切り分けまでで、単独の音色判定は
行っていない）。

## 56曲統合

PoCが通ったため56曲コンテナ統合へ進めた。媒体
`ROUTE_A_F_ALL56_TRIAL01`（private作業領域のみ）：bin
740,795,328byte、SHA-256
`b2c3fceb2dda8890ab5dcbb2d4e1b7ffd70dd074b0d0b7a7314095cf51e1fdb7`、
CHD 485,468,585byte、SHA-256
`5c53310f6524961b15dcb9f38fb5b0243c263499d4af054aa9dc24cc58f9ef1c`
（chdman verify成功、総324,050セクタ、挿入86,900セクタ、
diag `0x80211868`、head 16／chunk 8）。旧機能・○/×・
サウンドテスト57項目は入れていない。本人確認に値する状態
56曲媒体でも1run確認した（SS保存カード：タイトルSS再生、
オプションSS表示、サウンドテストNo.2再生、タイトル往復。
TARGET_PLAYS=7、UNDERRUNS=0、CD_ERRORS=0、capture無音窓は
遷移のみ、repeatなし）。ただし56曲全曲の再生確認ではない。

## hostテスト

- C hostテスト5本（ring／CD／PoC／features／voice）は変更前後で
  全合格・出力同一。既存7件失敗はこの組み合わせでは再現せず
  （変更前も全合格だった）。
- `tools/test_route_a_targets.py` 新設6件合格（F形式SEQ抽出、
  hook数・一意性、設定フラグ語の両作同アドレス等）。

## 未確認

- 56曲全曲の再生確認（確認したのはタイトル曲・No.1・No.2・
  No.5。archive 16／33の識別は静的設定表までで、実機選曲は
  未確認）。
- 戦闘・会話→マップ・動画・保存・デモ・インターミッション等の
  場面網羅。CD占有率が場面で足りるか。
- 旧機能（□/R1/顔guard）、○/×、サウンドテスト57項目。
- EON/NON shadow候補値、ボイス停止CDコマンド送信先、
  archive 55の用途。
- 本人環境での安定性、実機。Driveアップロードとpushは
  行っていない（親が判断）。

## 段階2：旧機能・○/×・サウンドテスト57項目接続（2026-12-20）

### 実装

- 旧機能（□戦闘スキップ＋マップ上HP/ダメージ/MISS表示、
  R1プロローグ早送り、会話顔画像guard）と○早送り・
  ×戦闘アニメーション終了をFへ接続した。定数は
  `tools/route_a_targets.py` の `FEATURE_CONSTANTS` に
  完結編値／F値を並置し、residentビルド時に
  `RA_FEAT_*` として解決する。F値は旧F実装ソース
  （`driver/skip/f_skip_probe.c` 等）の検証済み定数で、
  全件が旧ソース中に字面で存在することを照合した。
  MISS表示のdescriptor色／オフセットのpass対応は
  両作で逆であり、Fは旧F実装の対応を採用した。
- ボイス停止CDコマンド送信先をFで特定した：完結編
  `0x8010872c` に対しF `0x80103908`（停止本体内の
  相対位置＋0x68／＋0x80で一致、命令列92/96一致）。
  ボイスは切らない現行仕様（次ボイス割込みと○/×
  ラッチ時の戦闘終了停止のみ）を維持する。
- 戦闘merge区間はFで `0x80011b65`–`0x80011bea`
  （gate／commit／commitスタックoperandが一律
  −0x3b、スクリプトbyte125/133一致）。
- サウンドテスト57項目（変換56曲＋ファンファーレ）を
  再現した。原作53項目表は実行時に複写し、追加4項目
  （archive 33／44／67／68、表示「033」「044」「067」
  「068」）を後置する。archive 55／56／57は隠す。
  ファンファーレ（archive 68）は仕様通り原作再生で、
  SSを通る経路はない（タイトル直前はカード未ロード、
  オプションでSSへ変えても既に過ぎている）。未対応・
  未確定ではない。選曲維持は既存機構（選択index保存＋
  再入場時pad注入）でindex 56まで動作確認した。
- hookはF合計56件（core 36＋旧機能13＋サウンドテスト
  7）＋自動SetMem。loaderのパッチ上限は旧Fと同様に
  引き上げた（wrapper 2,448byte、上限4,096byte内）。
- 表示素材はprivate payloadのSHA固定検査をFでも同様に
  扱う（MAP_EFF.BIN 19,964byte、meta 782byte、SHAは
  ビルダー設定に固定）。ただしmeta実ファイルが手元に
  なく、今回の媒体には表示素材を入れていない。
  素材なしでは戦闘スキップ表示は安全側に倒れて
  発動せず、通常戦闘が進む。metaはマップ場面の
  savestateから旧抽出式で採取し、固定SHAと一致する
  ことを確認してから使う（未実施）。

### 媒体

`ROUTE_A_F_ALL56_TRIAL02`（private作業領域のみ、
表示素材なし）：bin 740,795,328byte、SHA-256
`73b8ca6240366d1378dab8a36b9cad1b916e3869c7acb7c55d653710dee4994c`、
CHD 485,468,950byte、SHA-256
`38257d35aab1f7c01ca8a483dc93987250740e5348519b06053ea04840b5628f`
（chdman verify成功、diag `0x802119f8`、head 16／
chunk 8、56曲、hook 56件）。

### 検証run（DuckStation、RAM 16MB、CD Read/Seek
Maximum、Preload ON）

- サウンドテスト57項目（SS保存カード）：No.57「068」
  表示、末尾超過でも末尾維持、ファンファーレ原作再生
  と停止、オプション往復後の再入場でNo.57へ選曲復帰
  （保存index 56、復帰注入60回、diag[504]=57、
  diag[505]=16）。TARGET_PLAYS=6、UNDERRUNS=0、
  CD_ERRORS=0。
- 56曲sweep（SS保存カード、No.1〜No.57順次再生）：
  全曲で音声区間あり、無音窓は曲替わり遷移の約2秒
  のみ、repeatなし。No.18（archive 16）、No.54
  「033」（archive 33）、No.56「067」（archive 67）、
  No.57「068」表示確認。TARGET_PLAYS=61、
  NATIVE_PLAYS=4、UNDERRUNS=0、CD_ERRORS=0。
- 曲3（No.3＝archive 46、オプションBGMと同一曲）
  切り分け：本人報告「オプションでもサウンドテスト
  でも正常再生されない。他曲は問題なし」。静的には
  SEQ・素材・コンテナ配置とも完結編と同一（archive
  46は両作でSEQ同一、素材SHA同一、コンテナオフセット
  も同一）。ローカルでは再現しなかった：TRIAL01／
  TRIAL02、SS保存、PS→SS切替直後、同一曲キャッシュ
  再利用（停止→再再生）、オプション再入場3回、sweep
  順次再生のいずれも無音・repeat・UNDERRUNSなし。
  症状の形（無音／繰り返し／速度／ノイズ／途切れ）と
  入り方（SS保存済みか切替直後か、直前に再生した曲）
  が分からないため、推測修正は入れていない。
- 新規開始：プロローグ→主人公設定到達、SS再生継続、
  UNDERRUNS=0、CD_ERRORS=0。主人公設定の決定入力が
  ローカル操作で進められず（○/×/△/□/START/方向は
  カーソル移動のみ確認、TRIAL01でも同挙動のため
  段階2の退行ではない）、戦闘・会話→マップ・保存・
  インターミッション等の場面網羅は未実施。

### 完結編回帰

- hostテスト：Python 8件、C 5本（-O2）全合格。
  （-O0のPoCテスト7件失敗は変更前からある最適化
  依存で、-O2／ASan+UBSanでは合格。）
- 完結編resident／boot再ビルド（TRIAL69入力）：
  段階1時点のコードとELF・coreともbyte一致。
  TRIAL69原coreとは段階1のentry変更分だけ異なる
  （段階2の変更による差ではない）。

### 未確認（段階2時点）

- 表示素材metaの採取・SHA照合と、素材入り媒体での
  □戦闘スキップ＋HP/ダメージ/MISS表示の実働。
- ○早送り・×終了・R1プロローグ・顔guardの実働
  （接続と静的照合まで。プロローグ到達は確認、
  R1保持の効果は未確認）。
- 戦闘・会話→マップ・動画・保存・デモ・
  インターミッション等の場面網羅、往復・再入場・
  タイミング違い。
- 曲3異常の再現と症状の形。
- EON/NON shadow候補値の実働確認、archive 55の用途、
  本人環境・実機。

## 段階2続き（2026-12-20）表示素材・PAD_BASE修正・TRIAL04

### 表示素材meta

- 第1話マップ場面savestateから旧抽出式で採取したmetaは
  固定SHAと不一致だった。原因は採取位置のずれで、
  VRAM cache stripの実データが場面により1ピクセル右
  （x833起点）に置かれる。sliceごとに2byteずらすと
  完結編metaとの差は25byteまで減り、内訳は本物の
  F／完結編差15byteと行境界のゼロ化10byteだった。
- ずらし＋行境界10byteを完結編metaの値で補うと
  SHA-256が固定値
  `97cf3ed6c712958f6ec3ed1126f54d04b218e93f7cbd5b5baa8b285b8893ab7b`
  に完全一致した（782byte）。この再構成metaと
  MAP_EFF.BIN（19,964byte、固定SHA一致）を入れて
  素材入り媒体を組んだ。戦闘最終確認プロンプト画面
  での直接採取でも同じ1ピクセルずれで、旧抽出式
  そのままでは固定SHAに一致しなかった。

### PAD_BASEの誤り（○/×常時ラッチ）

- 素材入りTRIAL03の戦闘で、通常・○保持・×の
  どれでもFF diagが同一（235フレーム）になり、
  戦闘が常に早送りされていた。原因は
  `tools/route_a_targets.py` のF `pad_base` 導出で、
  manifestの `pad_held`（戦闘pad、base+20）から
  4を引いていたため、base+20が定数表
  （`0xfffb`、○/×ビット常時1）を読んでいた。
- `pad_base = pad_held - 20` に修正した
  （base+4/+2＝プロローグpad、base+20/+18＝戦闘pad、
  完結編と同配置）。サウンドテスト選曲復帰の
  pad注入位置もこれで完結編と同じ配置になる。
  `tools/test_route_a_targets.py` に配置関係の
  テストを追加し9件合格。

### TRIAL04媒体

- `ROUTE_A_F_ALL56_TRIAL04`：bin 740,821,200byte、
  SHA-256
  `c294d7398d674db271f80db6ba4bda10ef01ff1ed9f7748541f3936dedbe0e38`、
  CHD 486,079,643byte、SHA-256
  `8ab0270815efee0128a478197189ff4f02563659db5aabd714b8a2284cd8c4bf`、
  diag `0x80211e38`、head 16／chunk 8、56曲、
  hook 56件、素材script/metaとも固定SHA一致、
  chdman verify成功。Drive未配置。

### 検証run（DuckStation、RAM 16MB、CD Read/Seek
Maximum、Preload ON）

- 主人公設定の詰まりは解消した。カードなしでは
  ○で決定でき、SS保存カード条件でボタンが
  効かなかった原因は未特定のまま。タイトルデモ
  戦闘に入った場合はSTARTでタイトルへ戻れる。
  スーパー系・リアル系とも第1話マップ到達、
  会話→マップ遷移を確認した。
- □戦闘スキップ＋表示：スーパー系第1話の反撃
  プロンプト（トロスD7対ボスボロット）で□を押し、
  アニメーションへ遷移せずマップ上でHPバーと
  ダメージ数字（76）を表示し、経験値表示を経て
  次の反撃プロンプトへ進んだ（ボスボロットHP
  3500→2730）。diagはaccepted=1、bypassed=1、
  display phase=7、prepared=1、assets=1、
  UNDERRUNS=0、CD_ERRORS=0。リアル系第1話でも
  同様にスキップが成立した（トロイホースHP
  7000→6445）。MISS表示の目視は未確認。
- ○早送り・×終了（リアル系第1話、ザク改対
  トロイホース、同一プロンプトから）：通常は
  戦闘627フレーム（FF 5フレーム＝決定押し分のみ）、
  ○保持は403フレーム（約1.56倍、FF 331フレーム、
  追加step 1652）、戦闘開始直後の×は356フレーム
  （x latch=1、追加step 2793）。いずれも
  UNDERRUNS=0、CD_ERRORS=0、無音窓なし。
- R1プロローグ早送り：プロローグ会話でR1保持＋
  ○送りによりPROLOGUE_EXTRA=2165を確認した。
- 会話顔画像guard：プロローグ〜マップ会話で
  PORTRAIT_REQ=54、RETAINED=20、FWD=34を確認した。
- サウンドテスト57項目（SS保存カード、TRIAL04）：
  No.57「068」表示、ファンファーレ原作再生と停止、
  オプション往復後の再入場でNo.57へ選曲復帰
  （保存index 56、復帰注入60回、diag[504]=57、
  diag[505]=16、TARGET_PLAYS=6、UNDERRUNS=0、
  CD_ERRORS=0）。オプションのサウンド表示はSS。
- 曲3異常は今回もローカル再現なし。症状の形の
  回答待ちのため推測修正は入れていない。

### 未確認（段階2続き時点）

- MISS表示の目視、SS設定での戦闘・会話→マップ
  場面の曲再生（今回の戦闘検証はPS設定）。
- 動画・保存・デモ・インターミッション等の
  場面網羅、往復・再入場・タイミング違いの残り。
- SS保存カードで新規開始した際に主人公設定で
  ボタンが効かなかった原因。
- 曲3異常の再現と症状の形。
- EON/NON shadow候補値の実働確認、archive 55の
  用途、本人環境・実機。

## 残り検証（2026-12-20）EON/NON・archive 55・曲3

### EON/NON shadow候補値の確定

候補値EON `0x80150a84`／NON `0x80150a88` は正しい。位置対応ではなく
意味論で確認した。

- Flush末尾（`0x800fe070`〜`0x800fe11c`）：KOF `0x80151188/8a` を
  mode0、KON `0x80150a80/82` をmode1でキー操作関数へ渡した後、
  `0x80150a84/86` の24bit maskをmode8で `0x800fe448` へ、
  `0x80150a88/8a` をmode8で `0x800fe158` へ渡す。後者はSPUレジスタ
  番号 `0xcc/0xcd`（EON `0x1f801d98/9a`）と `0xca/0xcb`
  （NON `0x1f801d94/96`）をそれぞれ指定する。Flush後はKOF・KON・NONが
  消去され、EONだけ保持される。
- KeyOn（`0x80100304`〜）：tone mode byte（`0x8015129a`）bit2で
  `0x80150a84/86` のvoice bitをset/clearし、続いて
  `0x80150a88/8a` のvoice bitを消去（ノイズoff）してKONを立てる。
- EXE全体の参照走査でもEON lo/hi各10件・NON lo/hi各6件が全て
  サウンドライブラリ内にあり、初期化で4maskとも消去される。
  旧F記録（[PS1_EFFECT_FEASIBILITY.md](PS1_EFFECT_FEASIBILITY.md)、
  [PS1_VOICE_TRANSACTION.md](PS1_VOICE_TRANSACTION.md)）の値とも一致する。
- 実働：既存検証savestate群でEONは保持maskとして密な値を取り
  （例 `0x3ffbef`、`0x007f8c`）、予約voice 22/23のbitはEON・NONとも
  常に0だった（residentのshadow消去が効いている）。NONは全snapshotで
  0だった（Flushごとに消去され、採取時点でノイズvoiceが保留されて
  いなかったことと整合する。ノイズ発音中の実値採取はしていない）。

manifestの `candidates` とビルダーの読み取りは値そのままである。
キー名の移行（candidates→confirmed）はコード変更を伴うため未実施で、
値の確定とは分ける。

### archive 55の用途調査

用途は特定できなかった。対象外・サウンドテスト非表示のままにする。

- archive 55はcue66（cue→archive表 `0x80127164`）。隣のcue67/68は
  archive 56/57（本人確認済みの本編未使用データ）で、cue69〜77は
  空archive 58〜66を指す。
- 参照が見つからなかった経路：原版サウンドテスト53項目（欠番archiveは
  33・44・55・56・57で、33は本編使用・44は起動曲）、EXE内埋め込み
  スクリプトの要求パターン、SCEDATA.BIN内の要求パターン候補、
  武器override表19件。EXE内の `60 00 42` 一致は命令・データの偶然で
  要求ではなかった。全経路で未使用と証明したわけではない。
- SEQは21,944byte・1,923音・14ch。テンポは78→127BPMで終盤に
  ritardandoがあり、全長約106秒、音量CCが1,692件と突出する。
  エンディング的な構造だが、用途の根拠にはならない。
- 完結編archive 55も同じ曲である（音数1,923一致、SEQは+20byte、
  テンポ・program・tone・sample数一致）。完結編62ルートからも
  外れている。
- SS側対応先は特定できなかった。SSサウンドテスト59項目の欠番は
  record 37・48・60・61・63・64で、37・48・61はarchive 33・44・67に
  対応するため、形式上は60・63・64がarchive 55/56/57の候補になる。
  しかしテンポ・音数・尺・旋律n-gram・音高クラス分布のいずれでも
  対応を裏付ける一致は得られなかった（既知対応でもこれらの指標は
  弱く、SS収録なしの証明には使えない）。
- 仮にcue66が要求されても、SEQはresident設定表にないため原作再生
  経路に落ちる。無音にはならない。

### 曲3異常の再現条件探索

曲3（No.3＝archive 46／SS record 50／cue50、オプションBGMと同一曲）の
静的検査では異常は見つからなかった。

- SEQ 4,320byteはsize＋FNV-1aが全80archive中で一意で、同sizeもない。
- 設定値：コンテナoffset 77,006セクタ、937セクタ、イントロ7,244
  block（約4.6秒）、ループ52,477 block、全長約37.9秒。
  56曲中で小さい側（セクタ数で7番目、SEQ sizeで5番目）だが、
  イントロはhead容量8,192 block内である。
- コンテナ配置はTRIAL01・TRIAL04両媒体とも素材スライスとbyte一致し、
  前後曲（archive 45終端＝77,006、archive 47開始＝77,943）とも
  重ならない。

実働の追加探索：既存のローカル確認（TRIAL01／TRIAL02、SS保存、PS→SS切替直後、同一曲キャッシュ再利用、オプション再入場、sweep順次再生）では再現していない。今回追加を試みた条件（TRIAL01媒体でのオプション／No.3長時間再生、起動直後オプション、SSトグル連打、曲切替・停止再生の高速反復）は、共有Wine prefixで他検証runと並行したため、終了処理の競合でDuckStationが途中で終了し、有効な判定にならなかった。単独実行での再試行が残る。

症状の形が分からないため推測修正は入れていない。本人へ症状の形
（無音／繰り返し／速度／ノイズ／途切れ）と入り方（SS保存済みか
切替直後か、直前に再生した曲、オプションとサウンドテストのどちらで
先に気付いたか）の確認が引き続き必要である。

### 未確認（残り検証時点）

- archive 55の用途・SS対応先（上記のとおり特定できず）。
- 曲3異常の再現と症状の形。
- manifestのEON/NONキー名移行（値は確定済み）。

## 残り検証続き（2026-12-20）MISS表示・SS設定の戦闘／会話→マップ

対象媒体は表示素材入り `ROUTE_A_F_ALL56_TRIAL04`、検証はDuckStation
（RAM 16MB、CD Read/Seek Maximum、Preload ON）。他検証runとの競合を
避けるため専用Wine prefix・新規runディレクトリで実行した。競合下では
壁時計タイミングが大きくずれるため、キーholdは長め、画面遷移待ちは
参照画像一致（wait_image）を使った。

### MISS表示の目視確認

リアル系第1話の敵ターン反撃プロンプト列を□戦闘スキップで進め、
命中率0%の敵攻撃（ザク改ハンドグレネイド 対 ガンダム／アムロ、
反撃ハイパーバズーカ命中率100%、ガンダムHP 3400/3400）で□を押した。

- 戦闘アニメーションへ遷移せず、マップ上で表示phaseが進んだ。
- 先にガンダムのマップアイコン上へ白文字で `MISS` が表示され、
  続いて反撃ダメージ `-1665` とHPバーがザク改上に表示された。
  MISSは映像captureのフレーム抽出で目視し、字形のピクセル配置が
  実装の `miss_rows` と整合することも確認した。
- diag：SKIP_ACCEPTED=3、SKIP_BYPASSED=3、DISPLAY_PHASE=7、
  prepared=1、DISPLAY_MASK|SIDE<<8=259、ASSETS=1、
  UNDERRUNS=0、CD_ERRORS=0。
- 観測事項：反撃プロンプトでカーソルを「回避」に置いた状態では
  □スキップが発動しなかった（画面・diagとも変化なし）。コード上
  `ra_skip_enemy` が `RA_FEAT_ENEMY_MENU==0` を要求することと整合
  するが、仕様か不具合かは判定していない。

### SS設定での会話→マップ・戦闘の曲再生

カードなしで起動し、タイトルオプションでサウンドをPS→SSへ切り替えて
から新規開始した（スーパー系第1話）。オプション表示がSSであること、
diagのSS_ENABLED=1・EFFECTIVE_SS=1を確認した。プロローグ→主人公
設定→第1話会話→マップ到達→敵ターン戦闘（トロスD7 対 ボスボロット、
通常再生）まで進めた。

- 会話→マップ遷移を含むcapture（77.8秒）：TARGET_PLAYS 11→14、
  SEQ_TRACK 49→34、UNDERRUNS=0、CD_ERRORS=0。無音窓は
  21.8–24.1秒、31.3–33.4秒、63.2–70.0秒で、最後は出撃ムービー／
  場面遷移区間に対応する。repeat lag（0.3251／0.6502／1.3003／
  2.6007秒）相関はほぼ0で、繰り返し再生の形跡はなかった。
- マップ到達後も曲は継続し（49.2秒captureで無音窓なし、
  UNDERRUNS=0）、フェイズ終了→敵ターン→反撃プロンプトまで進んだ。
- 戦闘通常再生capture（53.9秒）：BATTLES=1、無音窓なし、
  repeat lag相関ほぼ0、UNDERRUNS=0、CD_ERRORS=0、FAULTS=0、
  IRQ_FALLBACKS=0、CD_START_FAILS=0。戦闘中もTARGET_PLAYSは
  増えず（17のまま）、SEQ_TRACK=14のままだったため、この戦闘では
  マップ曲がそのまま継続した形であり、戦闘専用曲への切替は
  この場面では確認できていない。
- 全行程の累計diag（戦闘終了時点）：PLAYS=21、TARGET_PLAYS=17、
  NATIVE_PLAYS=4、REFILLS=3242、UNDERRUNS=0、CD_ERRORS=0、
  TOGGLE_SWITCHES=1、REREQUEST=1、SEQ_SWITCHES=0。
  再同期に相当するREREQUESTは行程全体で1回のみだった。

### 未確認（残り検証続き時点）

- 戦闘専用曲へ切り替わる場面でのSS再生（今回の戦闘はマップ曲継続）。
- 会話→マップ遷移で曲冒頭が原作と一致するかの直接比較
  （無音窓とrepeat相関による間接確認まで）。

## 残り検証続き2（2026-12-20）場面網羅と主人公設定の切り分け

対象媒体は `ROUTE_A_F_ALL56_TRIAL04`、DuckStation（RAM 16MB、
CD Read/Seek Maximum、Preload ON）、専用Wine prefix・新規run
ディレクトリ。並行run競合下では実効速度が壁時計の0.27〜0.44倍
まで落ち、短いキーholdは取りこぼすため、800ms保持＋参照画像
一致待ちで操作した。入力取りこぼし自体は媒体の不具合とは
切り分けて扱う。

### 確認できた範囲

- タイトル放置デモ（SS保存カード）：ロゴ→著作権→タイトル→
  放置でデモ戦闘開始（HP変化で進行確認）、別runでは複数戦闘
  （ゲッター系・ガンダム等）を通ってSTARTでタイトルメニュー
  復帰。TARGET_PLAYS=2〜5、UNDERRUNS=0、CD_ERRORS=0、無音窓は
  遷移区間のみ。起動直後の動画再生はない。
- オプション往復・再入場（カードなし）：タイトルメニュー→
  オプション入場、×で戻るとカーソルは「スタート」へ戻る
  （再入場は右×3から）。オプション表示・遷移に異常なし。
- インターミッション入口（SS保存カード）：「スタート」で
  出撃ユニット選択画面へ入り、BGM継続、UNDERRUNS=0、
  CD_ERRORS=0。カード内容は実行前後で不変だった。
- 主人公設定の決定入力：カードなし／SYS読込み失敗時（PS再生）
  では○決定→確認「はい」→プロローグ会話まで進行する。
  SSをオプション切替で有効化した場合も進行する（前節）。
  原作F＋同じSS保存カードでも、プロローグ→主人公設定→
  ○決定→確認まで進行した。

### 主人公設定でボタンが効かなかった件の切り分け

再現条件は特定できていない。今回分かった条件差は次の通り。

- 改造版＋SS保存カード（DAT＋SYS入り）で「スタート」すると
  主人公設定へ行かず出撃ユニット選択へ入る。原作F＋同じ
  カードでは主人公設定へ行く。タイトルでのSYS読込み・展開が
  進行状態まで反映している可能性があり、原作との差異として
  残る。出撃ユニット選択では方向キーでカーソルは動くが、
  ○を複数回押しても「あと48機」・画面とも変化しなかった
  （SS保存カード・PS保存カードの両方。ただしPS保存カードも
  過去記録ではオプション表示がSSであり、PS条件の対照としては
  不完全）。
- DATを削除または改名したカード（SYSのみ相当）では、タイトル
  SYS読込みが rc `0x5002`（両スロット）で失敗し、SS設定が
  反映されずPS再生になった（TARGET_PLAYS=0、NATIVE_PLAYS=6）。
  この条件では主人公設定の○は効く。SYSのみのカードで
  タイトルSS反映が効かないことは、保存値の条件として残る。
- 以上から「SS設定そのもので○が効かない」形は確認できて
  おらず、効かなかった場面は出撃ユニット選択、または
  入力取りこぼし（短いhold・競合下の低実効速度）と同型の
  可能性がある。断定はしない。

### 未確認（残り検証続き2時点）

- デモセレクトからの動画再生と、動画中のBGM休止・復帰
  （操作経路がずれて到達できていない）。
- カードへの保存（インターミッション保存・SYS保存）と
  ロードの往復、保存値の再起動後反映。
- 出撃ユニット選択で○が効かないことが原作通りかどうか、
  および改造版で「スタート」が出撃選択へ入る差異の原因。
- SYSのみカードでタイトルSYS読込みが失敗する原因。
- 主人公設定でボタンが効かなかった元の再現条件。

## 曲3ダブりの切り分けと refill-ahead guard（2026-12-20）

本人確認（TRIAL04）：曲3以外は正常、曲3はオプションでも
サウンドテストでも同じ決まった箇所がダブって聞こえる。
素材自体は聞き比べで正常と本人確認済み。

### 切り分け結果

- Fの56曲全ての素材スライスは完結編TRIAL69とbyte完全一致
  （流用であり再変換ではない）。設定表の差はarchive 16・33の
  SEQ識別（size/FNV）のみで、曲3（archive 46）の設定・
  原作SEQ/VH/VB・再生パラメータは完結編と同一。変換・素材・
  配置・設定表は原因ではない。
- TRIAL04長時間capture（オプション＋サウンドテストNo.3、
  専用Wine prefix）を素材デコード波形と位置合わせすると、
  素材時刻9.3–11.1秒、22.3–24.1秒、35.3–37.1秒…と
  13.0秒（40slot）周期で約2秒（6slot）の汚染区間がある。
  汚染区間の波形は素材の現在位置ではなく
  **+2.601秒（8slot＝リング1周）先の素材**と一致する
  （小区間相関最大1.000）。つまり再生中のslotが、
  リング1周先のsourceで上書きされてから再生され、
  その区間が本来の位置でもう一度鳴る＝ダブり。
  オプションでもサウンドテストでも同型で、経路依存ではない。
- 仕組みは refill が再生位置を追い越すこと。slot完了検出は
  SPU IRQ flag（voice識別なしの1bitラッチ）であり、
  ストリーミング対以外のvoiceがarmed addressを読んだ場合の
  hitも実slot完了と区別できない。余分なhitの分だけ
  refillが先行し、再生中slotを上書きする。
  余分なhitの発生源そのもの（どのvoiceか）は未特定。
  完結編No.3 captureでは+2.601秒成分は見られなかった。

### 修正

- `ra_refill_allowed_slots(ticks, interval_x16)` を追加し、
  refill回数が tick数／測定slot間隔 で決まる
  「完了し得るslot数」を超えないよう defer する
  （`route_a_cue`、host test追加、diag[506]=defer回数）。
  測定間隔は公称値でcapする。Fのオプション／
  サウンドテストでは間隔推定が57tick/slotへ寄る場面があり、
  そのまま使うと正当なrefillまで止めてpendingが
  リングを周回する（TRIAL05でFAULTS=10を実測し破棄）。
  cap後は速いtick場面ではguardが緩くなる方向にだけ働く。
- TRIAL06媒体：bin 740,821,200byte、SHA-256
  `58e0e17f75fc25eb1df6e220ddb84fa34383b49565b753566eef07133dffd4e8`、
  CHD 486,079,668byte、SHA-256
  `b8888e72680d86a41dfb063097653b4f3bd4a9c118b11c5812794e23f4ef7537`、
  diag `0x80211ef8`、head 16／chunk 8、56曲、hook 56件、
  chdman verify成功。Drive未配置、push未実施。

### TRIAL06検証（DuckStation、RAM 16MB、CD Maximum、専用prefix）

- オプション長時間＋サウンドテストNo.1→No.3長時間
  （TRIAL04と同一actions）：汚染区間の小区間相関が
  素材9.25秒で0.698→0.976、10.0秒で0.911→0.985へ改善し、
  +2.601秒成分は検出されなかった。diagは
  TARGET_PLAYS=3、UNDERRUNS=0、FAULTS=0、CD_ERRORS=0、
  guard defer 149回。
- 高速反復actions（オプションSS/PS切替、サウンドテスト
  No.3選曲反復、オプション再入場）：TARGET_PLAYS=7、
  NATIVE_PLAYS=3、SS_ENABLED=1、UNDERRUNS=0、FAULTS=0、
  CD_ERRORS=0。
- host test `test_route_a_poc` 合格（guard境界条件含む）。

### 未確認（曲3guard時点）

- 本人環境で曲3のダブりが消えるか（最終判定）。
- 余分なIRQ hitの発生源の特定。
- TRIAL06での戦闘・会話→マップ、タイトル往復、
  他曲長時間（No.1・反復選曲の範囲では異常なし）。

## 残り検証続き3（2026-12-20）回避カーソルで□が発動しない件の判定

判定は仕様（不具合ではない）。修正は入れていない。

- 反撃プロンプトのメニューは kind 11、項目は
  0=反撃開始／1=武器／2=回避／3=防御。
  `RA_FEAT_ENEMY_MENU`（F `0x8014a3d3`、完結編
  `0x801544eb`）は kind で引く選択位置配列の
  kind 11 の要素であり、カーソル位置そのものである。
  TRIAL04実機（DuckStation、RAM 16MB、CD Maximum、
  Preload ON、専用prefix）で、回避へカーソルを
  置いた状態は kind=11・menu=2・operand
  `0x80011a4e`・depth 6 を実測した。この状態で
  □を押しても発動しないのは前節の観測通りである。
- □受付は pad edge の □ を ○ へ置換して原入力
  処理を1回呼ぶ方式であり、○の意味はカーソル項目
  ごとに違う。反撃開始（menu=0）では戦闘開始、
  武器／回避／防御（menu≠0）ではその項目の選択に
  なる。menu≠0 で受け付けると□が選択操作になり、
  戦闘開始にはならず、pendingも次のプロンプトで
  破棄される。`menu==0` 要求は「□＝反撃開始の
  スキップ版」に限定するための条件であり、旧F実装
  （`driver/skip/f_skip_probe.c`）・完結編実装とも
  同じ条件・同じhost test（別項目では受付しない）
  を持つ。F移植で生じた差ではない。
- 回避／防御は、○で選択するとカーソルが反撃開始
  （menu=0）へ戻り、命中率表示も更新される
  （実測：回避選択で敵命中率100%→71%、自軍は
  `---%`、分類byte `0x801453ed`=253）。その状態で
  □を押すとスキップが成立する。TRIAL04で回避
  選択後に□を押し、アニメーションへ遷移せず
  マップ表示を経て次の反撃プロンプトへ進んだ
  （ボスボロットHP 2730→2093、diag accepted=1、
  bypassed=1、commits=1、display phase=7、
  fault=0、prepared=1、mask=1、CD_ERRORS=0）。
  表示側も回避（253）／防御（252）／反撃不能
  （251）の結果flag正規化を持ち、旧Fでも防御・
  回避MISSの選択後□が確認済みである
  （[F_BATTLE_SKIP.md](F_BATTLE_SKIP.md)）。
- host test `test_route_a_features` 合格
  （menu≠0 の拒否を含む）。

未確認：完結編実機で回避カーソル位置のmenu値
そのものは今回測っていない（コード・定数・
host testは両作同一条件であることまで）。
武器項目（menu=1）で□が無効であることも
同じ条件から従うが、実機では未確認。

## 残り検証続き4（2026-12-20）カード／SYS問題の切り分けと修正

検証はDuckStation（RAM 16MB、CD Read/Seek Maximum、
Preload ON、専用Wine prefix・新規runディレクトリ）。
対象媒体はTRIAL06と、修正を入れて組み直した
TRIAL07（bin 740,821,200byte、SHA-256
`89950091bd14c17a34d73561e97464ea2735d8f1f1fc70814938d61726621306`、
CHD 486,079,765byte、SHA-256
`f395973f19e4480ad8c8575d112dcecf2ce0091384dd1ac1fb29b8f629bcbfae`、
diag `0x80211f48`、chdman verify成功。Drive未配置、
push未実施）。

### 「スタート」で出撃ユニット選択へ入る差異

原因はタイトルでのSYS展開だった。SYS読込み
ハンドラ（F `0x8006a728`）はoperand低ニブル0で
SYSファイル（0x3e80byte）を `0x801c0000` へ読み
checksumを検証する。展開ハンドラ（F `0x8006ab10`）
はその全域をゲーム状態へ写す：設定構造体
（buffer+0x208、0x10cbyte）、部隊・パイロット表
（+0x5f8／+0xa98／+0x1098）、進行状態
（+0x1f98、0x80byteを `0x80147678` へ）等である。
タイトルで展開すると保存済み進行状態が残り、
「スタート」が主人公設定ではなく出撃ユニット
選択へ入る。原作F＋同じカードでは、直接
「スタート」でも、オプション入場→退出→
「スタート」でも、プロローグ→主人公設定へ進む
ことを確認した（オプションのサウンド表示は
ステレオ）。

修正：タイトルでは展開せず、検証済み読込み
bufferから保存音源bit（設定フラグbit4、Fは
buffer+0x21c、完結編は+0x202c。markerは
+0x218／+0x2028で、0xffは展開ハンドラと同じく
弾く）だけを実設定フラグ語とマネージャbyteへ
反映する。オプション入場時の原作読込み・展開は
従来通りである。完結編も同じ経路に変わるため、
タイトル時点で反映されるのは音源選択だけに
なる（他の保存設定はオプション経由が原作通り）。

TRIAL07検証：

- SS保存カード（DAT＋SYS）：タイトルSS再生
  （SS_ENABLED=1、TARGET_PLAYS=4、設定フラグ
  0x1c1、UNDERRUNS=0、CD_ERRORS=0）、
  「スタート」→プロローグ→主人公設定→○決定・
  確認→会話まで進行。カードは実行前後で不変。
- SS保存SYSのみカード（下記修正版）：同上
  （TARGET_PLAYS=4、load rc 0x6006）。
- PS保存SYSのみカード（SYS設定bit4を立て
  checksumを直したもの）：PS再生
  （TARGET_PLAYS=0、NATIVE_PLAYS=6、設定フラグ
  0x1d1）、主人公設定へ進行。従来の「PSカード」
  はFのSYS設定位置（+0x21c）ではなく完結編位置
  （+0x202c）のbitを反転していたため、Fでは
  SSのままだった。
- オプション往復（SS保存カード）：表示SS、
  退出後「スタート」→プロローグ→主人公設定。
  TARGET_PLAYS=6、UNDERRUNS=0、CD_ERRORS=0。
- host test：`test_route_a_targets`（SYS配置
  offsetの検査を追加）10件合格、
  `test_route_a_poc` 合格。

### SYSのみカードで読込みが失敗した件

ゲーム側の不具合ではなく、検証カードの作りが
原因だった。DATのdirectory frameをfree化／改名
した際にframe末尾のXOR checksumを直しておらず、
カードopenが失敗してload rc 0x5002になっていた。
checksumを直したSYSのみカードでは、TRIAL06でも
TRIAL07でもload rc 0x6006でSSが反映される
（TRIAL06では展開も走るため出撃選択へ入る。
DATの有無はSYS読込みに影響しない）。

### 出撃ユニット選択で○が効かない件

その画面は上記タイトル展開でのみ到達していた
保存状態の画面であり、修正後は「スタート」から
入らない。原作で同等場面へ到達できるか試したが、
手元のカードでは到達できなかった：DATは完結編
用で、F用に改名してもロード一覧は空（○無効は
空スロットの挙動）、コンティニューは「マップ上で
一度もセーブしていないのでコンティニュー
できません」と表示される。正規のインターミッ
ション／出撃選択で○が効くかどうかは、Fの
DAT保存データがないため未確認である。

### 未確認（カード／SYS時点）

- 正規の出撃ユニット選択（インターミッション
  経由）での○操作。FのDAT保存データが必要。
- 完結編でのタイトル音源反映のみへの変更の
  実機確認（offsetは展開ハンドラから特定し、
  host testで固定したまで）。
- カードへの保存（SYS／DAT）と再起動後反映の
  往復、本人環境・実機。

## 曲3ダブり再切り分けとセンサーvoice上限（2026-12-20）

本人環境（Android DuckStation）ではTRIAL06でも曲3のダブりは
直らなかった（症状形は前節の通り：13.0秒周期・約2秒汚染・
+2.601秒先の上書き）。前提から疑い直した記録。

### guardが本人環境で効かない理由（構造）

- tick guardの上限は `ticks / 測定interval` であり、intervalは
  hit間隔そのものから測る。余分なhitはintervalを短く測らせる
  ため、上限は余分hitの混入率そのもので緩む。TRIAL04/06の
  最終diagでは interval推定16 tick/slot（公称19.5）まで
  下がっており、この時点で上限は実完了数の1.22倍まで
  許容する。汚染burstは40slotで約6slot＝先行6であり、
  slot40時点の許容量（40×0.22≒8.8）以下なので、推定が
  16まで下がった後はguardは一度もbindしない計算になる。
  ローカルでdefer 149回・汚染消滅だったのは、推定がまだ
  公称寄りの局面でbindしたためと整合する。
- tick供給が公称より遅い環境（過去に本人のサウンドテストで
  tick実効13%低下を実測）では、interval推定はさらに短く
  測れ、上限はさらに緩む。つまり「tickが遅い」ことと
  「hitが余分」なことはtick由来の上限では原理的に
  区別できない。閾値調整では解決しない。

### 余分hit発生源の候補

- TRIAL04 savestateのvoice shadow（F `0x80150fc0+16v`）では、
  原作voice 0–15のうち2・14（SSA `0x275f0`）、5（`0x43ba0`）、
  8・11・12・13（`0x3a6f0`）のsample startがリング範囲
  （L `0x25fc0`–`0x35fc0`、R `0x35fc0`–`0x45fc0`）の内側に
  あった。全て音量0・管理recordのstate 0で、再生が終わっても
  sample loopを読み続ける形（key-off後もSPU voiceは読み
  位置が進む）と整合する。解放済みVAB領域へリングを確保した
  ため、旧BGMの残留voiceがリング内を読み、armed addressと
  一致した瞬間にIRQ flagを立てる候補になる。完結編で
  起きなかったのは、VAB配置・リング確保アドレス・残留
  voiceのsample配置の差で説明できる。
- ただし「どのvoiceが、どの汚染窓でflagを立てたか」の
  直接証拠は取れていない。発生源の特定は候補止まりであり、
  修正は発生源に依存しない形にした。

### 修正（TRIAL08）

- 再生位置の取り方をhit/tickから外した。第3の予約voice
  （pairの直下、通常21）を無音センサーとし、slot境界ごとに
  loop-start flagを持つ無音sample（8 block/slot、
  pitch=曲pitch/64、全曲pitch `0x1000`で正確に1slot/block×8）
  をpairと同時にkey-onする。hardwareがloop-start通過時に
  LSAXへ現在blockアドレスを書くため、LSAX読み戻しが
  「センサーが進入したslot」＝完了slot数の上限になる。
  refillはこの上限を超えない（diag[507]=完了slot、
  [508]=defer回数、[509]=re-key回数/dead、[510]=センサー
  アドレス、[511]=index/voice/状態）。sampleは64slot分で、
  slot 60到達でre-keyしてbaseへ繰り入れる（re-keyのpoll
  遅延は上限が再生位置より遅れる方向にしか働かない）。
- センサーが確保できない・pitchが64で割れない・LSAXが
  16hit進んでも動かない（watchdog）場合は従来のtick
  guardへfallbackする。センサー確保はリングと同時に
  行い、解放もリングと同時（VAB heapの寿命を変えない）。
- 構造上の保証：上限は実再生と同一pitch比で進むSPU内の
  別voiceの読み位置であり、tick速度・hitの真偽・余分hitの
  発生源に依存しない。上限以下では、書き込み先slotは
  再生中slotより前に完了したslotだけになる。
- 純粋関数 `ra_sensor_slot_index` を追加しhost test追加。
  併せて `test_route_a_poc` の未初期化 `layout`（-O0でのみ
  失敗していた既存不具合）を初期化した。host test
  `test_route_a_poc` は -O0/-O2とも合格。
- TRIAL08媒体：bin 740,823,552byte、SHA-256
  `bd95532954c6f3751ce18eeec4d8b7230c4bbc20af4305bca81ff788437ef325`、
  CHD 486,624,754byte、SHA-256
  `d9c527890ebab2a9a14b23a69a93829b98a6193d9e7711e403cfd0ba6587fbfd`、
  diag `0x802125b8`、head 16／chunk 8、56曲、hook 56件、
  機能アセットはTRIAL07と同一（script/meta SHA一致）、
  chdman verify成功。Drive未配置、push未実施。
  この媒体には未commitのTRIAL07修正（カード／SYS）も
  含まれる（統合は親担当）。

### TRIAL08検証（DuckStation、本人寄せ設定）

設定はRAM 16MB、CD Read/Seek Maximum、Preload ON、
VRAM 2MB、起動／カード／読み込み中早送りON（本人環境と
同じ項目をローカルharnessで再現）、専用Wine prefix・
新規runディレクトリ。

- オプション長時間＋サウンドテストNo.1→No.3長時間
  （TRIAL04と同一actions、title照合thresholdのみ厳格化）：
  TARGET_PLAYS=3、UNDERRUNS=0、FAULTS=0。波形照合では
  オプション区間120秒・サウンドテストNo.3区間104秒とも
  残差比0.35超の窓は0件で、+2.601秒成分は検出され
  なかった（TRIAL04では同型照合で汚染窓が検出された）。
- センサーdiag（同run最終）：完了slot 303、defer 2,145回、
  re-key 13回（累計）、dead化なし、センサーvoice 21、
  アドレス `0x45fc0`（このrunのリング直後）。tick推定の
  完了slot 273に対しセンサー303と差があるが、波形が
  正常であることと合わせると、tick側が公称より約1割
  遅れて数えている局面であり、センサー上限が再生位置を
  追い越していないと判断する根拠になる。
- tick guardのdefer（diag[506]）は0で、bindしたのは
  センサー上限のみ。

### 未確認（TRIAL08時点）

- 本人環境（Android）で曲3のダブりが消えるか（最終判定）。
  ローカルのtick/SPU追従とAndroidの実効速度差は残るため、
  センサー上限がAndroid DuckStationでもLSAX読み戻し通り
  進むかは本人環境での確認が要る。LSAXが進まない場合は
  watchdogがtick guardへ落とすため、TRIAL06同等以下には
  ならない設計だが、その場合ダブりは残る。
- TRIAL08での戦闘・会話→マップ、タイトル往復、高速反復
  切替（今回のrunはタイトル→オプション→サウンドテスト
  の範囲）。
- 完結編targetへの同修正の実機確認（コードは共通、
  センサーvoice・pitch条件は同じ。Fで確認した範囲まで）。
- 余分hit発生源の確定（上記候補のうち、どのvoiceが
  どの窓でflagを立てたか）。

## 曲3センサー方式の残存弱点修正（2026-12-20）

### 弱点

センサーsampleは64slot分で、slot 60到達時のre-keyで
baseへ繰り入れる前提だった。全poll文脈が4slot分
（約1.3秒）以上止まると、re-keyされないままセンサーは
sample末端（end+repeat）へ達してLSAXが小さいindexへ
巻き戻る。従来の `sensor_poll` はそのindexをそのまま
現在位置として採用するため、`sensor_completed` が
最大で約60slot後退し、refillがその分滞留する
（ダブり方向ではなく補充滞留／underrun方向の故障）。
カードアクセス等のpoll停止は実在する。

### 修正（TRIAL09）

- 純粋関数 `ra_sensor_wrap_fold(prev_index, idx, slots)`
  を追加（`route_a_cue`）。`idx < prev_index` を周回と
  判定し、baseへ1sample分（64slot）を折り込む量を返す。
  re-key経路は呼び出し側がindexを0へ戻すため周回とは
  見えず、re-key閾値（60）以上のidxも折り込まない。
  `sensor_poll` はre-key判定の前にこのfoldをbaseへ
  加える。diag配置は変えていない（周回回数の専用
  カウンタはない）。
- 残る限界：停止が1sample分（64slot、約21秒）以上に
  及ぶと、LSAXだけでは周回回数を数えられず検出できない。
- host test `test_route_a_poc` にfoldの境界条件
  （周回・通常前進・不動・re-key閾値 crossing・無効
  readback・合成した完了上限が単調であること）を追加し、
  -O0／-O2とも合格。
- TRIAL09媒体：bin 740,823,552byte、SHA-256
  `20843164dfaefc7e3d4cf0fa111b0e5d0a5b7cac037eb529a510e8c198b66b44`、
  CHD 486,624,837byte、SHA-256
  `bf32f6152252768816c7d0e0c6037d3099d0ad1461b89f6e025030e3e0012969`、
  diag `0x80212648`、head 16／chunk 8、56曲、hook 56件、
  機能アセットはTRIAL08と同一（script/meta SHA一致）、
  chdman verify成功。Drive未配置、push未実施。
  この媒体には未commitのTRIAL07／TRIAL08修正も含まれる。
  なお組み直しの途中、map meta指定なしでpayload 0の
  媒体を2回作って破棄しており、最終媒体はmap meta
  指定ありのものである。

### TRIAL09検証（DuckStation、本人寄せ設定）

設定はTRIAL08と同じ（RAM 16MB、CD Read/Seek Maximum、
Preload ON、VRAM 2MB、起動／カード／読み込み中
早送りON、専用Wine prefix・新規runディレクトリ）。

- オプション長時間＋サウンドテストNo.1→No.3長時間
  （TRIAL04と同一actions）：最終diagは
  TARGET_PLAYS=5、UNDERRUNS=0、FAULTS=0、CD_ERRORS=0、
  SS_ENABLED=1、tick guard defer（diag[506]）=0。
- センサーdiag（同run最終state）：diag[507]=完了slot
  106、[508]=defer 522回、[509]=re-key 8回でdead bit
  なし、[511]=index 46・voice 21・activeでdead bit
  なし。[510]は0だが、これはstate取得時点でリングが
  解放済み（リングアドレスdiagも0）でセンサーも
  解放された後の値であり、[511]は最終poll時点の
  センサー状態を示す。センサーのdead化は起きていない。
- 波形照合：TRIAL09 captureは、検証済みのTRIAL08
  captureと一定offset 9.1907秒で波形相関1.0000、
  0.25秒窓851件（250秒分）の残差比は全て0.35以下
  （最大でも0.35に遠く及ばない水準）で一致した。
  +2.601秒成分は検出されなかった。素材波形への直接の
  位置合わせは今回のcaptureでは再現できなかったため、
  照合相手はTRIAL08 captureである。

### 未確認（TRIAL09時点）

- poll停止を意図的に作る条件（カードアクセス／画面
  生成の重なりで全poll文脈が4slot以上止まる状態）は
  このharnessでは作れず、周回foldの実機での発動は
  未確認である。foldの正しさはhost testの範囲。
  長時間runで周回が実際に起きたかどうかも、diagに
  周回カウンタがないため分からない。
- 本人環境（Android）での曲3のダブり解消（最終判定）。
- TRIAL09での戦闘・会話→マップ、タイトル往復、
  高速反復切替。
- 64slot以上のpoll停止（LSAXでは検出できない）。

## F完成（2026-12-20本人判定）

- 2026-12-20 23:07 JST、本人がTRIAL09を試し
  「曲3正常に再生された。Fも完成とする」と判定した。
  曲3ダブりの最終判定はこれで解消済みになる。
  現行基準はF TRIAL09（CHD 486,624,837byte、SHA-256
  `bf32f6152252768816c7d0e0c6037d3099d0ad1461b89f6e025030e3e0012969`）。
- 曲3ダブりの原因と解消の経緯は上記各節の通り。
  TRIAL06のtick guardは、間隔推定をhit自体から測る
  自己参照構造のため、余分なhitが混ざると上限が緩み、
  本人環境では一度もbindしない計算になっていた。
  TRIAL08／09では再生位置の取り方をhit／tickから外し、
  無音センサーvoiceのLSAX読み戻しを完了slot数の上限と
  する方式へ置き換えた。TRIAL09ではセンサーsampleの
  周回foldも追加した。本人環境で曲3が正常に再生された
  ことで、この方式が本人環境でも成立したことが確認
  された。
- 本人の完成判定をもってFは完了とする。完結編TRIAL69と
  あわせ、両作とも現行方式（SS版実出力の44.1kHzステレオ
  ADPCMストリーミング再生）で完成した。
- 完成判定は本人のものであり、下記の未確認項目を
  確認済みへ書き換えるものではない。未確認は未確認の
  まま残す。

### 未確認のまま残る項目（完成時点）

- デモセレクトからの動画再生と動画中BGM休止・復帰。
- カード保存・ロード往復と、保存値の再起動後反映。
- 戦闘専用曲へ切り替わる場面でのSS再生。
- 正規の出撃ユニット選択での○の動作。
- TRIAL09での戦闘・会話→マップ、タイトル往復、
  高速反復切替。
- 周回foldの実機での発動（host testの範囲まで）。
  64slot（約21秒）以上のpoll停止はLSAXでは検出
  できない限界も残る。
- 余分なIRQ hitの発生源の確定（候補止まり）。
- 完結編targetへのセンサー方式の実機確認（コードは
  共通だが、完結編はTRIAL69の方式のまま完了している）。
- 本人環境・実機での長時間連続プレイ。
## Fのみfastmem試験（2026-12-21、TRIAL10）

本人の指示（2026-12-21）で、Fだけにfastmem
（BIOS memcpy／memset高速化）を適用した試験媒体を
組んだ。完結編には適用していない。完成版の記録・基準
（F TRIAL09）は上書きしていない。作業ブランチは
`f-fastmem`。

### 実装方式

旧方式Fで実績のある `driver/skip/f_fastmem.c` を、
意味論を変えずに現行residentへ移植した
（`driver/route_a/route_a_fastmem.c`）。

- FのEXEにあるBIOS veneer 2箇所をjumpへ差し替える。
  memcpy veneer `0x8010ec1c`（BIOS A0/42）と
  memset veneer `0x8010ec2c`（BIOS A0/43）で、
  preimageは旧方式ビルドと完全一致を確認した。
  差し替えは先頭wordをjump化し遅延slotを0にする形で、
  旧方式と同じ。hookは4件追加（F合計60件）。
- 高速経路はキャッシュ側の原作RAM（2MiB）内だけに
  限定し、符号付き長さと戻り値の慣例はBIOSに合わせる。
  範囲外（resident／拡張RAMを含む）はBIOSへfallback
  するため、ストリーミング再生側の挙動は変わらない。
- resident／boot両ビルダーの `--fastmem` 指定時のみ
  有効で、targetがF以外では指定自体を拒否する。
  既定ビルド（TRIAL09相当）のhook集合は従来と同一
  （単体テストで確認）。
- hostテスト（旧方式のテストを移植）で、重なり
  コピー・アライメント・長さ0〜257・範囲外fallback
  の一致を確認した。

### 媒体

`ROUTE_A_F_ALL56_TRIAL10`（private作業領域
`work/f-fastmem/route_a_f_all56_trial10/media/`）

- CHD 486,695,095byte、SHA-256
  `6b6052df98a6d076b7bf893b3bfdffc3745722e56fdff13fa15a28d097938991`
- bin 740,825,904byte、SHA-256
  `d4cefbef8d8fc3aa0c9bcb4d985c614b37bd2604b3bae743290a685a3d35ce36`
- diag `0x802129a8`、head 16／chunk 8、56曲、
  hook 60件、表示素材入り、chdman verify成功。
- TRIAL09との差分はfastmemのみ。他の変更は混ぜて
  いない。

### 検証（Wine DuckStation、本人寄せ設定）

- 起動→タイトル→オプション→サウンドテスト
  （SS保存カード）：TARGET_PLAYS=5、UNDERRUNS=0、
  CD_ERRORS=0。サウンドテスト57項目を確認。
  オプション往復・再入場も成立。
- 曲3（オプションBGM／サウンドテスト）：新規再生
  2回分を素材波形と照合し、+2.601秒成分（ダブり
  の署名）は検出されなかった。ダブりの再発なし。
- 新規開始→プロローグ（R1早送り PROLOGUE_EXTRA
  =2265）→主人公設定→会話→マップ到達。顔画像
  guard作動（要求34、保持20、転送14）。
- マップ上のイベント会話→移動フェイズまで進行し、
  画面表示・入力受付とも正常。□スキップは
  受付カウンタ accepted=1 を確認した。
- 全runでUNDERRUNS=0、CD_ERRORS=0。

### 未確認

- 戦闘アニメーションそのものの中での○早送り・
  ×終了の frame 数比較（戦闘プロンプト到達までの
  操作タイミングが検証用stateと合わず、今回は
  会話→マップ移動までの確認に留めた）。
- カード保存・ロード往復そのものの実行。
- TRIAL09との同条件での速度差の定量比較
  （速くなる場面の有無は未測定）。
- MISS表示の目視、本人環境・実機。

