# ストリーミング再生方式 F本編移植 現状調査（2026-12-20）

完結編で完成した現行仕様（[ROUTE_A_STREAMING_POC.md](ROUTE_A_STREAMING_POC.md)
§58まで、TRIAL69）をPS版F本編へ移植するための現状把握。実装・媒体作成は
行っていない。調査と記録のみ。原作binary・配布場所はrepoに書かず、
サイズ・SHA-256で識別する。凍結基準 `MOVIE_SAVE01_TRIAL01` は未変更
（所在未確認のまま）。

前提は完結編と同じ：DuckStation、RAM 16MB、CD Read/Seek Maximum、
Preload ON。配布しない。実機成立は前提でない。

## 結論の要約

- 音声素材はほぼ流用できる。SS版FとSS版完結編の `BGM.BIN` と
  `SDDRVS.TSK` はbyte同一で、Fの56ルートのSS record集合は完結編62枠の
  部分集合である。F固有のSS曲は0曲。完結編RAS2のうち56曲分
  （86,688セクタ）をそのまま使える見込み。
- 容量は44.1kHzステレオで十分収まる。実尺合計3,495.479秒、
  試算176.230MB、実RAS2換算177.537MBに対し、空きは269.156MB。
- 作り直しが要るのはPS側の接続部：EXEアドレス（hook・global・
  サウンドマネージャ・CDキュー・ファイルID表・オプション文字列）、
  F形式BGMアーカイブのSEQ抽出、媒体組立のF幾何、サウンドテスト57項目。
  タイトルファンファーレは原作再生のままが仕様であり、未対応・
  未確定ではない（理由は後述のタイミング。結果として完結編と
  同じ原作再生になる）。旧方式Fで特定済みのアドレスが相当数あり、
  完結編移植時の対応表（F→完結編）を逆向きに使える部分が多い。
- 未対応native枠は、Fでは使用確認済みBGMについては実質0枠。
  残るのは未使用・用途未確認のarchive 55/56/57だけである。
  ファンファーレarchive 68は未対応枠ではなく、仕様通り原作再生
  である（下記）。

## 1. F原版の同定

private作業領域の入力CHD 4点＋現行試験版のサイズ・SHA-256を再計算し、
[ROUTE_A_STREAMING_POC.md](ROUTE_A_STREAMING_POC.md) §7の入力同定表と
全件一致を確認した。

| 入力 | CHDサイズ | SHA-256（先頭） | 照合先 |
|---|---:|---|---|
| PS版F | 327,228,438 | `4ec1cda3…` | music-trial `ps-f` |
| SS版F | 363,841,443 | `221f113e…` | music-trial `ss-f` |
| PS版完結編 | 340,291,923 | `64d755b4…` | final-inputs `ps_chd` |
| SS版完結編 | 322,113,670 | `97165757…` | final-inputs `ss_chd` |

PS版F・SS版Fをchdmanで展開し、ISO9660でファイル抽出した（private側
`work/ps-f/`・`work/ss-f/`）。

- PS版F raw：536,406,528byte＝228,064セクタ、SHA-256
  `4cba0996…`。`tools/psf_trial_media.py` がSHA固定する原版
  （TOTAL=228064）と一致。PVDのvolume sizeも228,064。
  CDDAはtrack2 INDEX 00がLBA 214,264、INDEX 01が214,414
  （pregap 150セクタ）。記録の「228,064セクタ、CDDAはLBA 214,414から」
  を実物で裏付けた。
- 空き容量：80分360,000セクタ−228,064−常駐予備512セクタ
  （1MiB）＝131,424セクタ＝269,156,352byte＝269.156MB。
  記録の約269.2MBと一致（[tools/route_a_capacity.py](../tools/route_a_capacity.py)）。
- PS版Fファイル25点。`BGM.BIN` 13,831,376byte／`300343de…`
  （extent 1330）、`SLPS_017.27` 1,269,760byte／`8b02aae3…`
  （[CODEX_HANDOFF.md](CODEX_HANDOFF.md)の記録と一致）、
  `VOICE.STR` はextent 75352で終端が214,264（CDDA pregap開始）に一致。
  `NULL.DA` extent 214,564・27,648,000byteで終端228,064。
  root directory使用1,572byte／空き476byteで、追加3レコード
  （FCORE.BIN、SRWFMOD.EXE、RASALL.BIN）は収まる。
- SS版F raw：578,512,032byte＝245,966セクタ。ファイル34点。
  `BGM.BIN` 12,548,666byte／`97730ba4…`、`SDDRVS.TSK`
  25,316byte／`59301df6…` で、どちらもSS版完結編とbyte同一
  （[F_FINAL_PORT.md](F_FINAL_PORT.md)の「BGMとSDDRVS.TSKは完全一致」
  を今回の抽出でも確認）。

## 2. F全曲の実尺と容量

SS側の曲構成は完結編と同一：65 record、ループあり61・ループなし4
（record 46・48・56・61）、unsupported 0。したがって
[manifests/route-a-song-durations-20261212.json](../manifests/route-a-song-durations-20261212.json)
の実尺はそのままFにも使える。
[tools/route_a_song_durations.py](../tools/route_a_song_durations.py) は
`parse_bgm`／`durations`／`song_bytes` 等の関数はFにそのまま使えるが、
`main()` は完結編62ルート・完結編容量を固定しているため直接は使えない。
今回、関数を使ってF 56ルートの実尺表を生成した：
[manifests/route-a-f-song-durations-20261220.json](../manifests/route-a-f-song-durations-20261220.json)。

Fのルートは旧方式で確定した56件
（`tools/reconstruct_preview08_probe.py` の `MENU56_PAIRS`、
PS archive→SS record）。完結編62枠
（[manifests/final-routes-20261103.json](../manifests/final-routes-20261103.json)）
との関係：

- 共通56曲、F固有0曲、完結編のみ6曲（SS record 28・29・30・31・59・62）。
- Fで未使用のSS recordは9件（28・29・30・31・59・60・62・63・64）。
  うち60・63・64は完結編でも未使用。
- ループなし4曲は全てFルート内（archive 42／SS46、44／SS48、
  52／SS56、67／SS61）。完結編と同じ末尾無音ループ方式が使える。

実尺（イントロ＋ループ1周、ループなしは全尺、native変換）：

| 項目 | 値 |
|---|---|
| 曲数 | 56（ループあり52、なし4） |
| 合計 | 3,495.479秒 |
| 平均／中央値 | 62.419秒／65.923秒 |
| 最大 | 113.153秒（archive 25／SS record 25） |
| 最小 | 2.106秒（archive 44／SS record 48、起動曲） |

容量試算（ステレオADPCM、曲ヘッダ64byte、セクタ切り上げ込み）：

| レート | 試算 | 空き269.156MBとの差 |
|---|---:|---:|
| 22.05kHz | 88.148MB | +181.008MB |
| 32.0kHz | 127.900MB | +141.257MB |
| 44.1kHz | 176.230MB（86,050セクタ） | +92.926MB |

実RAS2（完結編生成済み62曲のうちF 56曲分）は86,688セクタ／
177.537MBで、試算との差はスロットパディング分。挿入総量は
RASALL 86,688＋FCORE約25＋wrapper約19＋PAD 150≒86,882セクタ、
総セクタ数約314,946で360,000以内、余り約45,054セクタ。
仮に完結編62曲コンテナを丸ごと入れても総約324,776セクタで収まるが、
Fで使わない6曲分（9,830セクタ）を入れる理由はない。
**全曲44.1kHzステレオで確定してよい。**

## 3. F側cue構成

PS版F `BGM.BIN`（13,831,376byte）を
`tools/ps1_analysis_archive.py` のpaired形式（開始／終了対80組）で監査した。
完結編 `F_BGM.BIN` は80境界値・79区間の形式で、Fとは構造が異なる
（[F_FINAL_PORT.md](F_FINAL_PORT.md)）。

- archive 80枠中、非空60枠、空20枠（58〜66、69〜79）。
- 56ルートで対応済み。非空で未対応は4枠のみ：
  - archive 55：旧No.56。用途・対応先未確定のまま本人指示で対象外
    （[MUSIC_STATUS.md](MUSIC_STATUS.md)）。使用箇所が確認できていない。
  - archive 56・57：旧No.57「とべ！グレンダイザー」・
    No.58「勇者ライディーン」。本人確認で本編未使用・データのみ収録。
  - archive 68：タイトル直前のファンファーレ（要求78）。
    SS側は通常BGMではなくADPCM.XAの音声ID 0x7f00、18,900Hzモノラル、
    130,944サンプル≒6.93秒（[F_TITLE_FANFARE_20261102.md](F_TITLE_FANFARE_20261102.md)）。
    完結編archive 68とbyte一致する。完結編でも原作再生のままだが、
    それは未対応・未確定ではなく仕様通りである（理由は下記の
    タイミング）。未対応native 14枠のうちファンファーレ以外の
    枠の用途とは分けて扱う。
- したがって未対応native枠の見込みは、使用確認済みBGMでは0枠。
  archive 55の用途が後で判明した場合だけ追加対応が要る。
- サウンドテスト：原版53項目（cue/label対 `0x8012ca74`、
  cue→archive表 `0x80127164`、[F_SOUNDTEST_TITLE_MAPPING.md](F_SOUNDTEST_TITLE_MAPPING.md)）。
  旧方式では追加項目を整理し、変換済み56項目＋ファンファーレ1項目の
  57項目表示が最終形（未変換の旧No.56〜58は非表示、
  [F_SOUNDSELECT_FILTER_20261102.md](F_SOUNDSELECT_FILTER_20261102.md)）。
  ストリーミング再生方式でも同じ57項目構成を再現するのが自然だが、選択表の書換えは
  旧方式ではresident内の表4byte変更だったのに対し、ストリーミング再生方式では
  原版選択表へのパッチかresident側の選曲維持機構との統合が要る。
  方式は未決定。
- ファンファーレは原作再生のままが仕様であり、未対応・未確定
  ではない（2026-12-20 08:30〜08:32 JSTの本人決定・訂正）。
  理由はタイミングである。ファンファーレはタイトル直前に鳴り、
  その時点ではメモリーカードをロードしておらず、保存済みSS
  設定がまだ反映されていない（既定PSの状態）。タイトルから
  オプションに入ってSSへ変えても、ファンファーレは既に過ぎて
  いる。つまりどの経路でも、SS設定が効いている状態で
  ファンファーレを通ることがない。SS化しても鳴る機会がない
  ため原作維持でよく、57曲目としてのストリーム追加はしない。
  結果として完結編と同じ原作再生になる。完結編で原作再生の
  ままだったのも同じ理由で仕様通りである。
  順序の確認：完結編TRIAL63（[ROUTE_A_STREAMING_POC.md](ROUTE_A_STREAMING_POC.md)
  §52）では、タイトルBGM（マネージャbyte 49、状態0x81）再生中に
  residentがSYS読込み・展開を1回呼び、保存設定を反映する。
  ファンファーレはタイトル直前＝タイトルBGM開始より前なので、
  この読み込みより前に鳴り、保存済みSSでもPS音源になる。
  Fでも同じ順序（ファンファーレ→タイトルBGM→SYS反映）になる
  前提で移植する。実測で順序が違う場合はその旨を記録する。

## 4. 完結編との差分

### SEQ特定方式

そのまま使える。Fの非空60枠全てでSEQ size＋FNV-1aの衝突は0件
（size単独の衝突は12,296byteの2件のみで、完結編と同じ組）。
最大SEQはarchive 18の32,068byteで、resident上限49,152byte内。
SEQバッファは両作とも `0x801a0008`（対応表で同値確認済み）。

ただし識別表はFのSEQから作り直す必要がある。同じSS recordに対応する
F／完結編archiveのSEQは54/56件がbyte一致したが、2件は異なる：
archive 16（同サイズ18,328byteで内容相違）とarchive 33
（F 5,204byte／完結編16,108byte、SS record 37）。
完結編の設定表を流用するとこの2曲を取り違える。
またresidentビルダー（`tools/build_route_a_resident.py`）の
`archive_seq()` は完結編の境界形式前提のため、Fの開始／終了対形式への
対応が要る。

### EXEアドレス

完結編resident・bootビルダーは完結編EXE
（`SLPS_019.24` 1,277,952byte／`94eda13d…`）のアドレスに固定されている。
F EXEは `SLPS_017.27` 1,269,760byte／`8b02aae3…` で、GPも異なる
（F `80145184`／完結編 `80147684`）。移動量は一律でない。

流用できる対応表が既にある：

- [manifests/final-address-bindings-20261103.json](../manifests/final-address-bindings-20261103.json)：
  F→完結編のglobal対応43件。resident定数のうちSEQ context表
  （完結編 `8015b0f8`→F `801501f8`）、control（`80154828`→`80145820`）、
  voice配列（`801500b8`→`80150a90`）、予約mask（`8012f9fc`→`8012d4fc`）、
  KON/KOF shadow（`8014f500`→`80150a80`、`8015bc08`→`80151188`）等は
  逆引きでF値が得られる。
- [manifests/final-hook-candidates-20261103.json](../manifests/final-hook-candidates-20261103.json)：
  Fの旧62 hookに対する完結編候補（54件一意）。完結編現行方式の49 hookのうち
  Play／全KeyOff／Pause／Resume／Volume／Stop／Closeの大半、Flush、
  tick tail、動画、directory、save handler、戦闘スキップの一部、
  顔画像guard、プロローグはF側の旧hook位置へ逆引きできる。
  ただしこれは命令列照合の候補であり、引数・global・元命令の保持は
  各点で再検証が要る（tick tailは候補位置が対応表と8byteずれる例がある）。

逆引きできず、F側で新規特定が要るもの：

- CDキュー一式：キューヘッダ・スロット表、キューAPI、同期読込み入口、
  CDドライバ入口、データ読込みstep上限（完結編では
  `8014fec8`／`80154618`、`8005a828`、`8005a6ac`、`8005c200`、
  `8005b1a4`／`8005b1ac`）。ファイルID表と未使用IDもF側で未特定。
  完結編では未使用IDは11・12・23〜28でID 11を使ったが、Fで同じとは
  限らない。**移植の最大の新規解析項目。**
- サウンドマネージャ：コマンド表、cmd5／cmd6フェード呼出し点、
  cmd12モノラル経路（マネージャbyte、ドライバモノラルフラグ、
  モノラルsetter）、設定フラグ語の実アドレス、オプション／
  ゲーム内コンフィグの値文字列（SS／PS表示）と生成関数、
  サウンドセレクト生成関数、入力更新関数。
- カード状態、EON／NON shadow、voice数、サウンドテスト選択値。
- ○早送り・×終了まわり：VM step呼出し点、task更新呼出し点、
  ボイスcmd13／14ハンドラ、戦闘状態の判定材料。完結編で新規実装した
  機能のためF側の旧記録がない。
- 戦闘スキップのenemy／condition handler slot（player／calculation／
  commitは逆引き可）。

### 旧機能のF側既存実装

旧方式Fには以下が実装済みで、ソースもrepoにある
（`driver/skip/`：`f_skip_probe.c`、`f_skip_display.c`、`f_portrait.c`、
`f_prologue.c`、`f_movie_clock.c`、`f_card_silence.c` 等）：

- □戦闘スキップ＋マップ上HP／ダメージ／MISS表示（BATTLE_SKIP06まで）
- R1プロローグ早送り（最大6倍）
- 会話顔画像の再利用guard
- 動画中BGM休止・カード保存中無音化（MOVIE_SAVE01）
- サウンドテスト57項目整理、タイトルファンファーレSS化

完結編現行方式の `driver/route_a/route_a_features.c` は、このF実装を
完結編アドレスへ解決したものなので、Fでは元の `driver/skip/` 実装と
F用MAP表示素材（`MAP_EFF.BIN` 19,964byte／`7d3d0652…`）に戻す形になる。
表示素材のSHA固定値はF用に取り直す。

○早送り・×戦闘アニメーション終了は完結編現行方式での新規機能で、
F旧方式にはない。ロジック（`route_a_voice_diag.c` 等）は流用できるが、
接続点アドレスは上記のとおり新規特定が要る。

### 媒体組立・loader

- 完結編の組立（`tools/assemble_route_a_media.py`）は挿入位置223,500、
  NULL.DA extent 223,650、SYSTEM.CNFの `SLPS_019.24`→`SRWFFMOD.EXE`
  置換を固定している。Fでは挿入位置214,264（VOICE.STR終端＝CDDA
  pregap開始）、NULL.DA extent 214,564、置換元 `SLPS_017.27`、
  起動名 `SRWFMOD.EXE`（DuckStation識別名 `SRWFMODEXE`、旧方式Fと
  同じ）への変更が要る。幾何は同型で、root directoryの空きも足りる。
- loader契約は旧方式Fのものが原形で、完結編用はscalar contractを
  4点書き換えた適応版（`tools/build_route_a_boot.py`）。Fでは原形側を
  使うのが自然だが、archive_policy（preserved-native）と
  BGM index幾何（Fは開始／終了対、完結編は境界値）の確認が要る。
  未確認。

### SYS共有と設定フラグbit4

完結編現行方式は設定フラグ語bit4（0=SS、1=PS、既定PS）を既存の
ステレオ／モノラル保存経路に乗せ、SYSへ永続化される。
Fと完結編でSYS（システムデータ）を共有する前提では、完結編でSSを
選択するとbit4=0が保存され、原版F／旧方式Fではモノラルとして
読まれる問題がある（この共有自体の記録はrepo内に見つからず、
前提として扱う。未確認）。

Fにも同じbit4意味論でストリーミング再生方式を入れれば、両作ともSS／PSとして
一貫して読めるようになり、共有はむしろ利点になる。残る問題は
原版F・旧方式Fを併用する場合のモノラル化だけで、これは完結編側でも
既に存在する性質であり、F移植で悪化はしない。
F側の設定フラグ語アドレスとSYS読込み経路（起動時反映、完結編§52相当）は
新規特定が要る。

## 5. 移植の見通し

### 流用できるもの

- SS音声素材：RAS2 56曲分（86,688セクタ）、実尺表、ループ境界・
  補正情報。生成し直しは不要な見込み（スライスのSHA照合は実装時に行う）。
- プレイヤー本体：リング補充、SPU制御、CDローダー状態機械、
  フェード（約0.72秒・フェードインなし）、選曲維持、hostテスト群。
  アドレス定数の差し替えが前提。
- SEQ特定方式（size＋FNV-1a）と設定表の生成方式。
- 旧方式Fの機能実装（戦闘スキップ＋表示、R1、顔画像guard、
  動画／保存無音化）と、F↔完結編アドレス対応表2種。
- 媒体組立の方式（挿入＋NULL.DA／CDDA後退＋静的検査）。

### F固有に作り直すもの

1. アドレス表：hook 49件相当、resident global定数、サウンドマネージャ、
   CDキュー・ファイルID表、オプション文字列・モノラルsetter、
   設定フラグ語、○／×接続点。各点preimage検証付き。
2. residentビルダーのF対応：F形式アーカイブからのSEQ抽出、
   56曲設定表（archive 16・33のSEQ差異を含む）、MAP表示素材のSHA固定。
3. bootビルダーのF対応：F EXE固定、loader契約のF原形、
   起動名 `SRWFMOD.EXE`。
4. 媒体組立のF幾何：挿入位置214,264、NULL.DA 214,564、
   SYSTEM.CNF置換、cue生成。
5. サウンドテスト57項目の再現方式。ファンファーレは仕様通り原作再生（上記タイミング）。

### 作業順序の提案

1. アドレス特定（静的解析）：CDキュー・ファイルID表を最優先に、
   サウンドマネージャ／設定フラグ／オプション、○／×接続点。
   対応表で逆引きできる分は先に確定させる。
2. ビルダー3点のF対応とhostテスト（アドレス表を差し替え可能な形にする）。
3. 2曲コンテナのPoC媒体で、名前注入・CDキュー相乗り・切替・
   SS／PS切替・フェードをDuckStationで確認（完結編TRIAL23相当）。
4. 56曲コンテナ＋旧機能（□スキップ、R1、顔画像guard）統合。
5. ○早送り・×終了の接続、サウンドテスト57項目。
6. 本人確認を挟みながら場面網羅（戦闘、会話→マップ、動画、保存、
   デモ、インターミッション）。

### リスク

- CDキュー・ファイルIDのF側構造が完結編と異なる可能性。
  未使用IDがなければ名前注入方式自体を見直す必要がある。
- FのCD交通量（VOICE.STRのXAボイス等）が完結編と違い、
  ローダー占有率16.4%下限を確保できない場面がある可能性。
  完結編でも場面依存の不安定さ（§53〜58）が残っており、
  Fでも同種の切り分けが要る見込み。
- アドレス候補の誤認。対応表は命令列照合であり、引数・globalの
  意味が同じ保証はない。preimage検証と段階的な実機（DuckStation）
  確認で潰す。
- archive 55の用途が判明した場合の追加対応（SS対応先の特定含む）。
- SYS共有の実態が前提と異なる場合、bit4意味論の両作一貫性が崩れる。
  実装初期にカード実物で確認する。

## 未確認事項（まとめ）

- F側CDキュー・ファイルID表・未使用ID、サウンドマネージャ各点、
  設定フラグ語、オプション文字列位置、○／×接続点のアドレス。
- loader契約のF原形がpreserved-native方針と両立するか。
- サウンドテスト57項目の再現方式。
- SYS共有の実態と、F側SYS読込み経路。
- archive 55の用途・SS対応先。
- 実ゲームでの一切の動作（本調査では媒体を作っていない）。
- 凍結基準 `MOVIE_SAVE01_TRIAL01` の所在（未確認のまま、未変更）。
