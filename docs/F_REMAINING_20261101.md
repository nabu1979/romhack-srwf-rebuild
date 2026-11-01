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

## 完了へ向けた残件

1. CD読込み対策はstage13で19→20・全60項目の有限確認を通過。通常戦闘・長時間へ確認範囲を広げる。
2. No.10の高域／パート、No.20冒頭音声、No.37のDSP／音量を、共通処理と原演奏に対応付けて改善する。
3. Fの未対応曲と正式PS/SS対応を整理し、全曲へ反映する。65登録をFの完成曲数として数えない。
4. 通常戦闘、ボイス／SE共存、ループ、連続切替と長時間動作を確認する。
5. [REDESIGN03_TRIAL01](../manifests/redesign03-trial01-drive.json)のCHD検証、raw復元一致、4分割ZIPからのCHD hash一致を確認しDriveへ配置済み。曲素材は変更していない。

無音・停止異音についての本人確認を全曲・全戦闘の合格へ拡張しない。旧Preview08の同一ソース復元は未達だが、再構成版を作業対象として進めており、旧版の捜索を作業停止理由にしない。
