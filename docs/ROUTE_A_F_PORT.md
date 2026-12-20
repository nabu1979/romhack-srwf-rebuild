# 路線A F本編移植 ビルダー対応・2曲PoC・56曲統合（2026-12-20）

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
