# F移植：2026-11-01の残件調査

対象配布版はREDESIGN02_TRIAL01。本人は数曲切替後の無音と停止時の異音の改善を確認済み。後続のNo.20読込み停止、No.10/20/37の音質は別件として継続する。条件は通常DuckStation、8MiB、CPU100%。

## No.20読込み停止

本人ステートSHA256 `f24cd995908f5861afc333598eef5ebdafdcb0100523a73d00a25ddc79ceac4c` を配布core/buildに照合。旧record15は演奏中で、bank pending=0。native load slot6が0x87、stage1。59セクタの読込みについて残数欄は符号付き−2、retry counter=1。同一媒体で再開後はretry=2。全CPU停止ではなく、CD読込みが失敗して再試行する状態。

CD callback 0x801060a8で期待LBA2583に対して到着LBA2586を観測した。比較不一致からエラー、再読込みへ進むコードとも一致する。debugger中断の影響は排除できないため、この観測単独を通常実行の時間測定には用いない。

同じステートの非公開コピーで限定介入を比較した。譜面更新srb_advanceだけを休止すると26 VSync後に59セクタの読込みが完了し、retry=1のまま。既存声のrefreshだけを休止してもretry=2となる。発音前検査だけの省略、単音準備のコピー削減だけでは改善しなかった。これらの介入は原因を絞る対照であり、音を省略する修正版として採用しない。

別の診断コピーでTimer1をHBlankカウンタに変更してsrb_advanceを計測。623呼出しの平均は約2.45ms、最大454走査線（約28.8ms）。重い区間は7〜17個の新規発音をまとめて処理していた。無発音の平均は3.81走査線、17発音は454走査線。CDの倍速セクタ間隔約6.7msを超える長い処理があり、平均負荷だけの評価では足りない。Timer1を変更した診断値であり、無改変版の厳密なWCETや全フレーム保証ではない。

### 実装した最適化候補

- `--single-voice`：単音準備時に24声分の一時配列を初期化・コピーする処理を除去。単音のepoch/lease/session検査とcommit順序を保持。300件の差分検査をUBSan付きで通過。
- `--voice-index`：発音管理の各音符に物理声番号を保持し、再検査で毎回24×24の検索を行う処理を除去。既存の所有権検査、音符の走査順、構造体サイズ32byteを保持。旧padding 1byteを使用するため、旧版のステートを新coreへ流用しない。既存5シナリオのgolden結果をASan/UBSan付きで通過。

両方とも明示指定する実験オプション。ホスト検査だけでCD停止の修正とはしない。stage12候補を別媒体として生成し、cold bootから19→20を実行。3秒後は旧record15のままで読込みが残り、即時切替の合格には至らなかった。同じ候補の診断用Timer1計測付きコピーを再開すると、読込み開始から279 VSyncで残数0、slot0x8aに到達した。診断条件では最大299走査線（約19ms）がなお残る。無改変候補の完了時間や全切替の改善を証明する結果ではない。

再現用コード：`tools/inspect_redesign02_cd.py`、`tools/test_rebuild_voice_single.py`、`tools/test_rebuild_voice_index.py`。後二者には復元workspaceを `--workspace` で指定する。ビルドは `tools/build_rebuild_stage1.py` の従来REDESIGN02指定に上記2フラグを追加する。原本、ステート、生成媒体、診断コピーは非公開。

### MAINへの譜面処理移行（stage13）

単なる高速化だけでは割込みを遮る時間が残ったため、native IRQ末尾は時刻ticketの追加とbank監視に限定し、譜面進行・発音をMAINへ移した。MAINの前後hookでそれぞれ最大4 ticketを消化する。個々のnative発音取引の排他は保持し、音符間はCD割込みを許可する。時計を間引かず、CPU速度も変更しない。`--main-ticks` は `--single-voice --voice-index` と合わせた明示指定。

通常DuckStation・8MiB・CPU100%、一致する媒体のcold bootで19→20を確認。読込み59セクタは26 VSync（約0.43秒）、retry=0で完了し、record16へ到達した。全60 SoundSelect項目をStopを挟まず順に選び、42変換曲と18原版曲の到達・fault0・bank pending0を検査した。各曲4秒後の保存であり、全曲末尾や全組合せの保証ではない。保存時の未処理ticketは全60件で0。

タイトル放置の戦闘デモでは、ゲッタートマホーク、ゲッタードラゴン紹介、シャインスパーク、ガンダム紹介へ進行した。30秒間隔の4状態はfault0、ticket pending=0/1。画面表示の速度は100%、game FPSは27〜30。全通常戦闘・全ボイス／SE・長時間の保証ではない。起動以来の最大ticket滞留146は観測されており、起動中を含む最大値を定常時の遅延と混同しない。

[状態・core/build識別](../manifests/main-ticks-stage13-checks.json)。`tools/inspect_main_ticks_stage13.py` は一致するcore/buildのみ解析する。旧版ステートはこの版へ流用しない。実装は `driver/rebuild/main_ticks.*` と `tools/rebuild_main_ticks.py`。queueの有界消化、保留中の追加、uint32周回をUBSan付きホスト検査で確認した。

## 曲別の切分け

### No.10 / No.20 / No.37の再変換

SS原本からcacheなしで再変換した18素材は現行canonicalとbyte一致。compile-report.jsonのbyte差もJSONとしては同一だった。3曲固有の後加工は確認できず、再変換だけでは音は変わらない。共通変換や実行時補正が正しいとの証明ではない。

### No.20「空飛ぶマジンガーZ」冒頭音声

冒頭の対象はSS record16、tick912、channel6、program17、sample22、key72、velocity127。直前CC7=120。元PCMのRMS8585.2736に対しADPCM復号は8584.1826、差−0.00110dB。素材変換で声全体を大幅に減衰させた形跡はない。現行REDESIGN02でStop後にNo.20を選び直し、record16への到達と冒頭20秒を録音。SS先頭10秒との単一位置合わせで包絡相関0.9942、クロマ0.9012、SS RMS0.126842／PS RMS0.093783。冒頭音声だけの音量差はまだ分離できていない。さらに声が鳴る時点の保存でnative program21（元program17/sample22）をSPU voice0に照合。pitch2048、ENV32759、Sustainであり、この時点で発音欠落・早期Releaseはない。SS側も半速pitchで、実演奏TLは21。素材のstatic TL=0だけから実音量を推定しない。[照合結果](../manifests/no20-opening-voice-20261101.json)。原演奏・実行時音量・ミックス／エフェクトの比較が残る。全曲音量を上げる対処はまだ行わない。

### No.10「THE WINNER」の新旧PCM比較

REDESIGN02とstage13を通常設定で録音し、同じSS参照の先頭10秒と単一時刻差だけで照合。8〜16kHzの絶対帯域差はそれぞれ−10.8755dB／−10.8611dBで、高域不足は読込み対策では改善しない。包絡相関は0.9691／0.9567、クロマは0.9262／0.9249。音量補正・時間伸縮はしていない。短区間の混合PCMから個別パート欠落は断定しない。

[stage13の入力hashと結果](../manifests/no10-stage13-audio-20261101.json)。再現：`python tools/compare_f_current_audio.py --compare <compare_audio.py> --ss <ss-record5.wav> --ps <録音PCM> --out <新しいJSON>`。原波形・ループ再標本化・SPU補間を単音で切り分けた。sample14/key74の8〜16kHz差は現行ADPCM＋Gaussianで−7.53dB、元波形から2倍密度で再標本化・ADPCM再符号化すると−2.17dB、4倍では−0.58dB。1秒の周期波形・一定pitchのモデルであり、曲全体の改善や安全な実装の証明ではない。全曲のbend/LFO pitch上限・bank容量・runtime metadataの更新が必要。現行配布素材へは未採用。

[単音結果](../manifests/no10-sample14-density-20261101.json)。`tools/probe_spu_sample_density.py --bgm <原本BGM.BIN> --instruments <record5/instruments.json> --adpcm <record5/samples.adpcm> --gaussian <512係数JSON> --record 5 --sample 14 --keys 60 72 74 79 --out <新JSON>`。係数はDuckStation `src/core/spu.cpp`（取得時SHA256 `275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d`）のgauss配列。source参照はlinear補間の周期波形、PS側は同配列の4tap演算。アタック・ADSR・ミックス・DSPは含めない。

### No.10：保存密度を変えた実ゲーム診断（未採用）

sample14だけを元SS波形から2倍密度で再生成し、譜面pitchとruntimeのsource ratioも同時に更新したstage14を作成。音量・EQ・ノート列・曲対応・エフェクト設定は変更していない。bankは103376→107072byte。固定range12とLFO余裕を含むpitch上限は約13840で、16383以内。

cold bootでNo.10へ到達し20秒録音。同じSS先頭10秒との8〜16kHz差はstage13の−10.861dBに対し−10.831dBで、差は約0.03dB。単音モデルの改善を曲全体の改善とは認めず、配布版には採用しない。[音声比較](../manifests/no10-stage14-audio-20261101.json)。[発音・約60秒後の状態](../manifests/no10-stage14-runtime-20261101.json)ではrecord5、bound1、fault0。対象native program14/key72はSPU voice0でpitch4066、ENV32759、Sustain。新波形とpitchが使われていることは確認できたが、他時点・全音の存在は証明していない。

SSのDSP戻りを切った参照との別比較では、stage13の1〜3kHz差は−6.44→−1.54dBへ縮む一方、8〜16kHzは−10.86→−10.50dBで残る。[dry参照比較](../manifests/no10-stage13-dry-audio-20261101.json)。中域のDSP差と高域の不足を一つの原因にまとめない。

再現：`tools/reconvert_no10_density.py --workspace <復元workspace> --baseline <再変換record5> --metadata <metadata-5.bin> --sample 14 --out <新しい非公開ディレクトリ>`。ビルドに `--asset-variant <生成先/asset-variant.json>` を明示指定する。`tools/rebuild_asset_variant.py` は元の埋込み素材hash・固定長・新素材hashを検査し、hostのprepared-clock生成とMIPS側で同じ譜面を使う。媒体生成もcoreに記録した同一manifestのVABだけを使う。canonical素材は変更しない。これは診断経路であり、一般的な音質向上の既定設定ではない。

### No.10：譜面上の継続音と実発音の不一致

REDESIGN03のsource tick9410で、channel9のkey60（note id136、sample14、開始8440・duration2078）は論理gateが継続中なのにnative layerのlive noteから消えていた。同時のkey72は残る。[原版候補の状態照合](../manifests/no10-stage13-gate-loss-20261101.json)。sample14を2倍密度にした診断でも同じ欠落があり、波形変換による現象ではない。

元allocatorは0x800ff238で予約maskを除外し、空き声がなければpriority・ENVの小さい声を再利用する。反映前のKONを保護する候補 `--protect-pending-keyon` を実装。custom BGMのnative keyon呼出し中だけ、既存予約maskへpending KONを追加し、戻り値にかかわらず元へ戻す。元の割込み排他・SE側の呼出し・Flushは維持する。stage16の同じtick9410ではkey60/72を含む全7 gateにlive noteが対応した。[候補の照合](../manifests/no10-stage16-gates-20261101.json)。ただし8〜16kHz差は−10.82dBで大きく残り、これを高域不足全体の解決とはしない。[候補PCM](../manifests/no10-stage16-audio-20261101.json)。連続切替・戦闘の確認中で、この段階では未配布。

`tools/audit_no10_gate_state.py` は一致するcore/build、再変換のshared-plans/instrumentsを指定して読む。構造体offsetは `driver/rebuild/player_layout_probe.c` を候補と同じMIPS-I flags/include順でコンパイルした.rodataから測定（dropped4680、stolen4684、last_tick776、loops772、notes840、gates248、note32byte、gate16byte）。古い音の所有権喪失も累積stolenに含まれるので、そのcounter単独を音抜けの個数にしない。初回譜面のみ対応し、loop後のIDへ適用しない。

### No.10：原演奏での波形別の切分け

SS元driverの演奏・音符・DSPを変えず、音色ごとの元PCM範囲だけをゼロにした比較を実施。無介入controlは既存SS参照の先頭10秒とsample完全一致。差分波形の8〜16kHzエネルギー／元全体の比はsample5が0.524、sample2が0.134、sample1が0.129、sample3が0.098、sample6が0.062、sample14が0.035、sample8が0.004。DSPやミックスを通った差分であり、独立stemの足し算や厳密な寄与率とは扱わない。

[入力hashと19波形の結果](../manifests/no10-source-contributions-20261101.json)。`tools/probe_ss_sample_contribution.py --reference-dir <no10-reference> --instruments <record5/instruments.json> --harness <ssf_reference_harness> --out <新しい非公開ディレクトリ>`。局所スペクトルと音符の時間的一致だけでは音色を特定し切れなかったため、原演奏への限定介入で調査対象を絞った。sample8の約1.4倍密度の実ゲーム診断も差が小さく（−10.854dB）、採用しない。現在はsample5を対象にする。

### No.37「ワルキューレの騎行」

ゲーム画面の題名、内部SS record36への到達を確認。短い音符列の従来照合に加え、元driverでSS full/dryを生成し、同じ配布版の録音と比較した。最初の録音は選曲操作が誤ってNo.1だったため除外し、record36を検査した別録音だけを採用した。

PS録音先頭20秒に対して、SS full参照は開始4.88秒、dry参照は4.86秒で包絡相関とクロマ類似度の等重み目的関数が最大。時間伸縮・局所gain補正なし。従来compare_audio.pyでの結果：

| 指標 | SS fullとの比較 | SS dryとの比較 |
|---|---:|---:|
| 音量包絡相関 | 0.7320 | 0.7510 |
| クロマ類似度 | 0.8930 | 0.8958 |
| PS RMS | 0.021989 | 0.021989 |
| 対応SS区間RMS | 0.064057 | 0.024233 |

[再現可能な集計](../manifests/no37-effects-comparison-20261101.json)は `tools/compare_f_song_effects.py` で生成した。引数は `--compare <既存compare_audio.py> --ps <record36確認済みPCM> --ss-full <SS full PCM> --ss-dry <SS dry PCM> --out <新しいJSON>`。音源hashと比較コードhashを記録する。

PSはSS fullより約9.29dB小さく、SS dryとは約0.84dB差。SS側のDSP戻りが大きく、PSはdryに近い。ただしSS full/dryも単純な定数倍では一致しない。sourceのsend量をPS側binary EONで近似している点は有力な調査対象。これだけで全差異の原因や発音欠落の不存在を断定しない。PS master88とSS側128等の音量条件も別途区別する。

### No.10：主対象sample5の再変換で高域差が縮小

元波形からsample5だけを4倍密度へ変換したstage17を、pending KON保護のstage16と比較。SS先頭10秒・元音量のままで、8〜16kHz差は−10.8198→−7.9214dBへ約2.90dB改善した。包絡相関0.96869、クロマ0.92568、録音clipping0。[入力hashと比較結果](../manifests/no10-stage17-audio-20261101.json)。sample14/8の試験と異なり、原演奏の限定介入で選んだsample5には全mixでも測定可能な効果があった。なお約7.92dBの不足が残り、完成とはしない。

音量・EQを変えず、保存密度と再生pitchを対で変更する。sample5は実譜面のkey57/59、PLFO depth0、mod flags0。固定bend range12を含む最大pitch約15488は16383以内。bankは103376→142784byte、増分39408byte。追加容量と発音枠の変更を含む連続切替確認は別に行う。

### No.37：pending保護だけでは継続音の消失が残る

stage16で全60項目の連続到達を確認したが、No.37のsource tick22000では8つの論理gate層のうち3層（channel0/key86/sample0・1、channel9/key91/sample7）がnative live noteに対応しなかった。いずれもforward loop音源。[状態照合](../manifests/no37-stage16-gates-20261101.json)。単層だけの検査を避けるため、監査器はgate.layersに従ってnote IDを展開し、各層のchannel/keyを元譜面と照合するよう修正した。

SSの6〜16秒に比較区間を揃えると、stage10→16の包絡相関は0.6054→0.5529、クロマは0.9125→0.9070で、pending保護だけによるNo.37音質改善は認められない。選曲履歴・発音時刻も異なるため、悪化原因を一つに断定しない。[stage10](../manifests/no37-stage10-matched-audio-20261101.json)／[stage16](../manifests/no37-stage16-matched-audio-20261101.json)。No.20のstage16録音も冒頭音声改善の根拠にはならない。[比較](../manifests/no20-stage16-audio-20261101.json)。

追加候補stage18は `--protect-active-keyon` を実装。custom native keyonの呼出し中だけ、pendingに加え、現在のepoch/session/note所有権が一致する継続声を予約maskへ加える。空き・release声を先に使い、失敗かつKON未追加のときだけpending保護へ戻して1回再試行する。既存予約maskは全returnで復元する。予約声はnative allocatorのage加算からも除かれるため、ageの推移まで元と同一とは主張しない。UBSan付き単体試験は既存予約bit保持、pending出力保持、成功／失敗、最大1回fallback、失敗時KON追加なら再試行禁止を確認。実ゲームは検証中で未配布。stage18のNo.10先頭10秒は同じsample5素材のstage17に対し8〜16kHz差が−7.9214→−2.4968dB、包絡相関0.96869→0.97202、クロマ0.92568→0.92705となり、clipping0。素材を変えない発音枠保護にも大きな改善効果があった。[stage18音声](../manifests/no10-stage18-audio-20261101.json)。20秒保存時点（source tick23330）はstage17/18とも4つの継続gateが全てliveであり、この時点だけでは先頭10秒の差の発生箇所は特定できない。[stage17 gate](../manifests/no10-stage17-gates-20261101.json)／[stage18 gate](../manifests/no10-stage18-gates-20261101.json)。

stage18のNo.37はsource tick20940で14層すべてlive、欠落0。[状態](../manifests/no37-stage18-gates-20261101.json)。stage16の保存tick22000とは異なるため、同じ瞬間の介入比較ではない。SS6〜16秒に揃えた音声比較では包絡相関0.5529→0.7770、クロマ0.9070→0.9167、PS RMS0.01947→0.02238へ改善した。[比較](../manifests/no37-stage18-matched-audio-20261101.json)。SS RMS0.05368との差は残り、DSP／ミックスの課題や聴感の受入を完了扱いにしない。最初のNo.37操作は自動操作ツールの30秒timeout（選曲27回と20秒録音を合算）で中断し、次の操作試行はX接続番号の誤りを修正した。採用録音は同一stage18の保存から再開し、record36を検査した03:08:24のPCMだけ。これら操作失敗をゲームフリーズとして数えない。

No.20冒頭のSPU左右volume4781は、元TL21の計算とゲーム指定master88から整数演算で完全に再現した。source envelope／effect前のdirect gain比は約−3.121dBで、曲全体に適用されるmasterに対応する。[入力hashと式](../manifests/no20-direct-level-20261101.json)。MIPS-Iで `offsetof(struct lp2_player, base.profile.master_left/right)` を測定し4828/4830、同版stateから88/88を読んだ。これは音声だけに余分な減衰を掛けた証拠ではなく、主観的な小ささ全体の説明でもない。stage18の連続19→20録音もSS先頭10秒のRMS0.12684に対してPS0.09299、包絡0.98745／クロマ0.90260で、冒頭音声が直ったとは主張しない。[stage18比較](../manifests/no20-stage18-audio-20261101.json)。

## 完了へ向けた残件

1. CD読込み対策はstage13で19→20・全60項目の有限確認を通過。通常戦闘・長時間へ確認範囲を広げる。
2. No.10の高域／パート、No.20冒頭音声、No.37のDSP／音量を、共通処理と原演奏に対応付けて改善する。
3. [全60項目の実際の対応と未対応範囲](F_REDESIGN03_CATALOG.md)を整理済み。未対応18項目の同定・変換と、既存候補の正式対応付けは残る。65登録をFの完成曲数として数えない。
4. 通常戦闘、ボイス／SE共存、ループ、連続切替と長時間動作を確認する。
5. [REDESIGN03_TRIAL01](../manifests/redesign03-trial01-drive.json)のCHD検証、raw復元一致、4分割ZIPからのCHD hash一致を確認しDriveへ配置済み。曲素材は変更していない。

無音・停止異音についての本人確認を全曲・全戦闘の合格へ拡張しない。旧Preview08の同一ソース復元は未達だが、再構成版を作業対象として進めており、旧版の捜索を作業停止理由にしない。

## REDESIGN04として配布

stage18を[REDESIGN04_TRIAL01](../manifests/redesign04-trial01-drive.json)としてDriveへ配置した。全60項目の連続選曲で要求11822回、fallback0、割当失敗0、観測待ち・fault0。No.20/37は20秒、その他は4秒後の到達確認。No.37の連続選曲後tick21870も8層すべてliveだった。[状態](../manifests/no37-stage18-catalog-gates-20261101.json)／[同じSS区間の録音比較](../manifests/no37-stage18-catalog-audio-20261101.json)。戦闘デモ4時点で進行・表示速度100%と演奏待ち0を確認。通常campaignの受入とは分ける。

発音診断の再現は `tools/inspect_f_voice_allocation.py --state <sav> --core <FCORE.bound.BIN> --build <build.json> --core-sha256 <hash> --build-sha256 <hash> --out <new.json>`。既存のコード窓とSPU schema検査を通した後、build symbolに対応するcounterだけを読む。原RAM・音源は公開出力しない。

## No.20音声の補間切り分け（追記）

[単体モデル](../tools/analyze_no20_voice_interpolation.py)で、SS16/sample22の有限PCM（8bit・15,743frames・ループなし）と実ADPCMを、観測済みpitch2048で比較した。末尾はゼロ延長し人工ループを作らず、EG/TL/音量/残響/伴奏を除いた条件。原PCMの線形補間に対しADPCM線形はRMS−0.00234dB、ADPCM+Gaussianは−0.52094dB。3〜8kHzは−0.91191dB、8〜16kHzは−6.47535dB。[入力hashと数値](../manifests/no20-voice-interpolation-20261101.json)。完全なSCSP/SPUエミュレーションや混合音の声量測定ではない。

この結果だけでは本人の「とても小さい」を説明できず、音声の単独ゲイン増量・EQ・密度変更は採用しない。先の共通master由来約−3.12dBと、伴奏/残響/発音寿命の影響は分けて扱う。No.20の聴感問題を解決済みとはしない。
