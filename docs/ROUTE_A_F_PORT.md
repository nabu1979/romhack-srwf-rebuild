# ストリーミング再生方式 F本編移植 ビルダー対応・2曲PoC・56曲統合（2026-12-20）

[ROUTE_A_F_SURVEY.md](ROUTE_A_F_SURVEY.md) の作業順序2〜4入口。
仕様は完結編現行仕様そのまま（[ROUTE_A_STREAMING_POC.md](ROUTE_A_STREAMING_POC.md)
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
再生になる（2026-12-20本人決定・訂正、[ROUTE_A_F_SURVEY.md](ROUTE_A_F_SURVEY.md) §3）。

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

- 回避カーソル状態で□スキップが発動しないことが仕様かどうか。
- 戦闘専用曲へ切り替わる場面でのSS再生（今回の戦闘はマップ曲継続）。
- 会話→マップ遷移で曲冒頭が原作と一致するかの直接比較
  （無音窓とrepeat相関による間接確認まで）。
