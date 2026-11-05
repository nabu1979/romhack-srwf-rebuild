# F完結編：BGM移植・戦闘スキップ

2026-11-03、本人がFをいったん完成とし、同じrepoでPS版F完結編へのSS版BGM移植と戦闘シーンスキップを指示。Fの完成基準は`7fe0f91fd9ae37358ce78f7e9e8bd7e46ce3428e`とMOVIE_SAVE01_TRIAL01。完結編のアドレス・媒体・配布物を別管理する。

## 入力確認

Driveのgame-imagesで新しいSS版「Rev A (11M)」と既存PS版の4分割ZIPを取得・展開。両者はCHDを格納。SSのISO volumeは`THE_SUPER_ROBOT_WARS_F_FINAL`、PSは`SLPS_01924`。PS実行ファイルとBGMは既存の[静的解析](PS1_SOUND_CONTRACT.md)のhashに一致した。[媒体識別情報](../manifests/final-inputs-20261103.json)。媒体・抽出物はprivateのみ。

SSのBGM.BINは65 record。BGMとSDDRVS.TSKは、従来Fの変換に用いた保存済み入力と完全一致した。この一致は変換素材の再利用を支持するが、SS F媒体全体と完結編媒体が同じという意味ではない。SS完結編の起動・エンディング等、BGM.BIN以外の経路は別途調べる。

PS完結編F_BGM.BINは80境界値からなる79区間、76非空曲。Fは80組の開始／終了対で構造が異なる。全76曲のSEQ/VAB構造監査を通過し、うち55曲はFの曲エントリと全byte一致。残り21曲は一致なし。[比較結果](../manifests/final-shared-scores-20261103.json)。曲番号だけでSS recordを割り当てない。

```sh
python tools/compare_f_final_archives.py --f /private/f/BGM.BIN \
  --final /private/final/F_BGM.BIN --out /private/shared-scores.json
```

## 実装の現在地と次の工程

入力確認に続き、完結編の60項目の選曲対応と61枠のBGM中間データを生成した。完結編用ランタイムは診断媒体で起動・1曲のSS再生まで到達した（末尾の続行記録）。戦闘スキップは未実装。配布可能な完結編CHDは未生成。

1. 一致55曲にFの確定対応を結び、残21曲のSS対応・使用箇所を確定する。
2. 完結編のnative BGM load/stop/fade、SE共存、IRQ/MAIN、CD、メモリー配置を検証して再生ドライバを接続する。Fの固定アドレスを流用しない。
3. 完結編の戦闘確定・アニメーション分岐・MAP表示を解析し、□による戦闘スキップを接続する。FのGPU packet分離と再入防止を引き継ぐ。
4. 通常DuckStation・8MiB・CPU100%で通常起動、曲切替、戦闘、動画、カード保存を確認し、CHD入りAndroid対応ZIPをDriveへ配布する。

作業領域は`/workspace/scratch/final/private`。入力CHDは`input/ss.chd`と`input/ps.chd`、抽出物は`ss-files`と`ps-files`。容量確保のためSS rawはhash記録後に退役した（CHDから復元可能）。古いF診断rawの一部はgzipで検証して圧縮、完成版FのCHDとDrive配布は保持している。

## 2026-11-03 続行分

原版完結編を通常DuckStationで起動し、タイトル・オプション・サウンドテストへ到達。PSの60項目表（RAM `8012ef40`）、cue→archive表（`80129568`）とSSの60 byte選曲表（file `42cf0`）を照合した。SS側は`42d34`付近で表を60byteコピーし、`42d78..42d9a`で選択曲をrequest領域`060d20ae`へ書く。SS TSR[23][36]とPS RAM曲名表の59/60件が一致。No.12のみFと同じ版差。[曲名照合](../manifests/final-soundtest-titles-20261103.json)。

一致55曲からの継承とmenu照合を統合すると62枠のSS対応候補が得られた。[対応表](../manifests/final-routes-20261103.json)。Fで配布していなかったSS record 28/29/30/31/59の既存変換候補を追加。record62はeffect設定を別途確認するため未組込み。未対応の14枠は短いcue・特殊用途も含めて使用箇所の調査が必要であり、未使用とは断定していない。

`tools/repack_final_bgm.py`は完結編の79区間／80境界を保持して、明示されたVABのみ置き換える。Fの開始／終了ペア形式は使わない。原本hash、VAB幾何、sample長、空区間の保護と全境界のroundtripを検査する。61枠置換したprivate `F_BGM.candidate.bin`は全76非空エントリの構造監査を通過し、未置換15枠と空3枠のbyte一致を確認した。原本hash違い・空枠変更・不正VABは拒否。[中間データ記録](../manifests/final-bgm-component-20261103.json)。EXEの埋込みindexは`80114e20`の320byteで原版と一意一致する。まだこの表へのパッチも媒体生成も行っていない。

Fの62 hookの周辺命令を即値・分岐先を除いて照合し、54か所に一意候補を得た。[候補](../manifests/final-hook-candidates-20261103.json)。これはアドレス差し替えの承認表ではない。特にデータ表・VM・BIOS stubは曖昧さがあり、各引数、global、元命令の保持を検証してから使う。次はnative音楽境界と全resident source内の固定アドレスを完結編用に解決し、最初の通常起動候補を作る。

## native音声APIアダプター

`driver/final/native_api.S`を追加。完結編の原版EXEを照合した10関数（発音・全KeyOff・Play・Volume・Stop・Close・Pause・Resume・Ramp・critical leave）を呼び出す。通常起動stateのGPは`80147684`でFの`80145184`とは異なる。O32の第5・第6引数を保持し、native呼出しの前後でGPを保存復元する。LIBSNDの移動量は`4e24`だがcritical leaveは`4e44`で、一律の加算は使えない。

`tools/build_final_native_api.py`は原版EXE全体と各対象128byteのhashを照合してからMIPS objectを生成し、未解決symbolが既存のcritical-enterだけであることを検査する。実際にビルド成功。[接続先・根拠](../manifests/final-native-api-20261103.json)。まだresident全体へlinkしておらず、ゲーム内の呼出し検証は未実施。残る固定global参照、VAB管理、MAIN/IRQ境界とloaderを完結編向けに移す必要がある。

## 固定globalの移植調査

`tools/map_final_native_addresses.py`を実装し、GP相対参照とLUI＋後続参照の局所データフローを追ってF/完結編の対応を抽出した。レジスタ上書きと分岐では追跡を止め、複数証拠が競合したアドレスは未解決とする。符号付き加算、OR、上書き、分岐、GP相対load、GP ORの6条件を確認。

主要20領域のうち15領域に一意の候補を得た。[global対応](../manifests/final-native-globals-20261103.json)。Fのcontrol `80145820`は完結編`80154828`、SEQ context pointer `801501f8`は`8015b0f8`。移動量は一律でない。voice配列はmember +6と+29の2参照から`801500b8`が基点候補で、全配列寸法とruntime所有権の検証は残る。これらはまだresidentへ適用していない。ランタイム接続完了・ゲーム内再生成功を意味しない。

## C側の移植コンポーネント

添字加算ADDUを挟む参照を追跡できるようにし、19/20主要領域を照合。残るSEQバッファ`801a0008`は完結編SsSeqOpen直前のLUI/ORIで同値を確認。VAB header表=`80151098`、状態表=`80155ab8`、bank address表=`8015bb60`、voice配列=`801500b8`。元の参照命令と対応が一致している。

`tools/prepare_final_c_sources.py`を実装。保存済みstage25のsource hashを確認し、明示対応表にないCのnativeアドレスがあれば拒否する。固定参照を含む7つのCコンポーネントをprivateへ生成し、MIPSで全7個コンパイル成功。[対応表](../manifests/final-address-bindings-20261103.json)／[生成・コンパイル証拠](../manifests/final-c-overlay-20261103.json)。アセンブリ内の分割アドレスとheaderは別途移植が必要で、この段階ではlink・媒体生成・実行をしていない。

再実行は`prepare_final_c_sources.py --workspace RESTORED_ROOT --build STAGE25/build.json --bindings manifests/final-address-bindings-20261103.json --out FRESH_PRIVATE_DIR --zig ZIG_PATH`。`--zig`省略時はソース生成のみ。原版Fのソースを直接上書きしない。

## 診断residentの全体リンク

`tools/build_final_resident_probe.py`を追加し、Cとassemblyをまとめたresident.elfの生成・全体リンクを完了。未解決symbolなし。[ビルド記録](../manifests/final-resident-link-20261103.json)。原版Final EXEとMAIN prologue／tick解放／allocator return／KeyOn returnの元命令を照合する。分割参照のtick busyは`80153b84`、voice countは`801545e8`に対応。MAINの復元LUIは`8014`から`8015`へ変更する。

このprobeはstage25素材セットであり、Final追加曲、F後段のskip/movie/save adapterは未統合（V2専用化はstage25に含まれる）。まだゲーム媒体へ組み込んでいない。toolchainのabicalls混在警告が残り、native呼出しの実行確認が必要。次は追加recordのdescriptor生成、Final用index形式とディスク配置・loaderの接続、通常起動での最初の曲再生を検証する。

再生成には`--workspace RESTORED_ROOT --baseline STAGE25_DIR --bindings manifests/final-address-bindings-20261103.json --exe ORIGINAL_FINAL_EXE --zig ZIG_PATH --out FRESH_PRIVATE_DIR`を指定する。


## 通常起動と最初のSS曲の実行

`build_final_boot_probe.py`でFinal専用の起動契約を生成した。原版EXE全体・resident各chunkのCRC、拡張RAM、初期化結果を照合してからhookを公開する。Fのentry/load size/SetMemだけでなく、埋込みBGM indexをFinalの`80114e20`・320byte・80境界へ変更。空区間を許すFinal形式を検査し、置換archive使用時はindex確認失敗から原版処理へ続行しない。

`plan_final_audio_hooks.py`で音声API・MAIN・tick・VABの35命令を照合し、symbolから接続を生成した。[接続表](../manifests/final-audio-hooks-20261103.json)。Fの停止ブロックより前にFinal固有の3回の呼出しが追加されており、単純照合で欠けていたvolume `80057698`／stop `800576a4`は、owner引数とvolume→stop→closeの命令列で確定した。サウンドテスト表のF用hookは除外している。

`assemble_final_boot_probe.py`は元のデータ末尾とCDDA pregapの間にcore・wrapper・必要ならBGM archiveを追加する。SYSTEM.CNF、root directory、PVDの3sector以外の元データsectorとCDDAの中身はbyte一致。CDDAとNULL.DAの開始位置・CUEを同じsector数だけ移動する。追加payloadはsector checksumと読戻し内容を検査する。原版EXEそのものは媒体上で維持する。

通常DuckStation（8MiB・CPU100%）で、hookなしの起動、35 hook経由の原版曲、PS archive45だけをSS record49へ置き換えたNo.1「時を越えて」を順に確認した。SS曲では`record=49, bound=1, fault=0, trial_fault=0`、譜面stepの進行とSPU発音を確認。`inspect_final_boot_probe.py`でstate中の全code範囲・全hook・320byte indexを生成物と照合する。音質比較や全曲動作の合格ではない。

停止ボタン操作ではSPU発音が0となることも確認した（bindingを残すfade停止の仕様）。続けて原版No.2「作戦立てる?」へ切替（独自binding解除、SPU発音11声）、No.1へ復帰（record49、binding有効、発音19声）を確認した。全時点でfault／trial_faultは0。[識別情報と実行値](../manifests/final-first-audio-runtime-20261103.json)。

stage25はSLIM01で採用したV2専用化済みのコア（F側SHA `0ebece0170fbfb2b4711d3f4c0ba387bb6835ea4abb4f3068bd9aff091400b83`）。`stage1-build.json`の6 symbol除去と整合確認維持を照合した。未統合なのは別componentのskip／待機／時計／動画／保存であり、V2専用化を再実装する必要はない。

この段階はprivate診断媒体のみ。素材とコアの追加曲対応、Fで解消済みの待機・音楽時計・動画・保存の修正のFinalへの移植、戦闘スキップが残る。stage25ベースの一曲成功をF完成版と同等の安定性と扱わない。原本、PCM、スクリーンショット、stateは公開しない。

再生成（すべての出力ディレクトリは新規private領域）：

```sh
python tools/plan_final_audio_hooks.py \
  --baseline STAGE25/hook-plan.json --exe PRIVATE/ps-files/SLPS_019.24 \
  --bindings manifests/final-address-bindings-20261103.json \
  --candidates manifests/final-hook-candidates-20261103.json --out PRIVATE/audio-hooks.json
python tools/repack_final_bgm.py --original PRIVATE/ps-files/F_BGM.BIN \
  --banks PRIVATE/one-bank.json --out PRIVATE/F_BGM.one.bin
python tools/build_final_boot_probe.py --workspace RESTORED_ROOT \
  --exe PRIVATE/ps-files/SLPS_019.24 --resident PRIVATE/resident02 \
  --hook-plan PRIVATE/audio-hooks.json --archive PRIVATE/F_BGM.one.bin --out PRIVATE/boot03
python tools/assemble_final_boot_probe.py --workspace RESTORED_ROOT --private PRIVATE \
  --boot-name boot03 --media-name media-boot03 --archive PRIVATE/F_BGM.one.bin
python tools/inspect_final_boot_probe.py --state PRIVATE/CAPTURE.sav \
  --boot PRIVATE/boot03 --out PRIVATE/runtime.json
```

`one-bank.json`は既存`banks.json`から`ps_archive == 45`の1件のみ選ぶ。hookなしは`--hook-plan`と`--archive`を省略、原版曲でのadapter試験は`--archive`だけ省略する。診断版の媒体ファイル名は共通のため、版識別にはbuild.jsonのSHA256を必ず用いる。


## 2026-11-05：時計・待機処理の移植と61曲descriptor

`driver/final/audio_clock.c`を追加。Fで採用した曲開始時だけの待越し除去、カード情報取得中の譜面保留、VSync待機／poll時の1フレーム1回のMAIN演奏処理をFinalへ移した。カード状態は`80147834`で単純な+2500移動ではない。VSync frameは`801310a4`、元関数は`80107740`。原版の複数参照と元命令を照合した。[対応根拠](../manifests/final-clock-addresses-20261103.json)。BIOS memcpy/memset veneerもサービス番号42/43で一意照合し、Fで検査済みの元RAM限定高速処理を再利用する。

builderの`--clock`は3つの内部呼出しをソース上で接続し、VSyncと2個のメモリー関数を加えた42 native命令（SetMem含む）を検査する。新adapterはGPレジスタ不使用を命令走査し、未解決symbolなしでリンク。曲開始前の除去・再開・同曲の時計保持・wraparoundの既存host試験をUBSanで通過した。

通常起動からタイトル／オプション／No.1を確認し、同曲継続中のnative tick・消化tick・譜面callbackがそれぞれ5398で一致。待機側からの演奏処理は5396回で、異常フラグなし。停止時はSPU発音0、再開完了後は23声。再開3秒時点はまだ無音の中間状態だったため、即時再開・読込時間短縮の成功とはしていない。[有限の実行記録](../manifests/final-clock-runtime-20261105.json)。この段階の媒体は一曲のみであり、動画と同期カード保存は別途Final対応が残る。

`prepare_final_extra_assets.py`はcanonical candidateの全入力・source lockを認証し、追加5record（28/29/30/31/59）のVABと譜面定義の世代を一致確認する。既存56曲の定義・profile・streamを保持して5曲を追記し、61曲の開始状態をhostで再生成・検査した。`build_final_resident_probe.py --clock --assets PRIVATE/assets61`による全体リンクも成功。BSS終端`805cacf0`で4MiBのloader範囲内。[component識別](../manifests/final-assets61-20261105.json)。61曲版の実行検証は次工程であり、このリンクを全曲動作確認とはしない。effect record62は引き続き対象外のまま調査する。


## 2026-11-05：完結編追加曲の発音とIO境界

61曲版の通常起動から、追加record30/28/29/31/59（No.37/38/39/40/59）の切替と譜面進行を確認。各captureのSPU発音は21/17/21/14/22声、bound=1、fault/trial_fault=0。さらに`prepare_final_effect62.py`でF採用済みの明示bus4/EON近似をrecord62（No.41、archive73）へ適用し、62曲descriptorを生成・リンクした。canonicalのadmissionは変更せず、出力側だけ明示policyを要求する。62曲版ではrecord62、SPU24声、bound=1、異常フラグ0を確認した。[追加曲の実行記録](../manifests/final-extra-audio-runtime-20261105.json)。音質やSS DSPとの同等性は未確認で、SPU発音だけを全曲合格とはしない。

戦闘VMの確認・計算・条件分岐・結果反映の対応を`inspect_final_skip_contract.py`で検査した。[対応契約](../manifests/final-skip-contract-20261105.json)。この検査はpatchを出さず、実際の戦闘stateで所有権とmember配置を確かめる工程は残る。FinalのMAP_EFF/MAP_BANKはFと異なるため、Fの表示payloadは流用しない。

`driver/final/blocking_io.c`でF完成版の動画・カード境界をFinalのsymbol参照へ移植した。動画呼出し800faf34→80068de4（idとskippable引数維持）、directory入口80058dc8、save handler表8012a484→8006d460を対象にする。保存handlerはFより処理が増えており、単純な関数先頭一致ではなくVM表の周辺handler群とカード処理の対応を確認した。元EXEのSHAとhook元命令を生成時に固定検査する。

同期IOでは所有中のBGMだけreleaseを短縮してPause/unbindし、戻り値を保持して時間の待越しを捨てる。非同期カード情報取得にはgeneration付きPause leaseを使う。`--clock --blocking-io`でresidentを組み込み、hook plan側にも同flagを指定する。loaderは46命令（SetMem含む）を許可し、saveの関数ポインタhookにも対応する。`python tools/test_final_blocking_io.py`は実際のC本体を使い、引数・戻り値、停止済み曲、エラー、tick wrap、排他、保存、directory、古いgenerationから再開しないことをUBSan付きで検査する。全体リンクは成功したが、動画終了・保存成功・保存後ロードのゲーム内受入れはまだ完了していない。F完成媒体は変更していない。


統合診断媒体boot08（配布名ではない）は62曲＋IO adapter、46 hook、loader 3388byte。[生成識別](../manifests/final-blocking-io-build-20261105.json)。通常起動から新規開始・プロローグまで進行し、directory呼出し1回、Pause/Resume各3回、error/active/lease=0を確認した。[実行記録](../manifests/final-blocking-io-runtime-20261105.json)。これは保存成功・保存後ロード・動画終了の合格とは別である。

`inspect_final_display_contract.py`でFinal MAP_EFFのHPバー（offset12dc、182byte）とdamage（offset1553、162byte）がFの該当subscriptとbyte一致することを確認。原版の表示関数9個に一意候補があり、queueはFinal enqueueの実命令からHEADER=801514c8、QUEUE=801516d0、QCOUNT=801518d0と導出した。[表示対応調査](../manifests/final-display-contract-20261105.json)。関数候補の全operand、VRAM metadata、member配置・描画所有権のruntime確認は残るため、まだ表示patchは発行していない。


インターミッションの空きデータ01へゲーム内保存を実行し、画面に第33話クリアの保存内容が表示されることを確認。保存handlerは2回、directoryは7回、Pause/Resumeは各12回、error/active/lease/fault/trial_faultは0。保存後の同曲継続captureでも譜面とSPU発音が進行した。保存途中のDuckStationステート保存は本体に拒否されたため、その時点の古いstateを証拠に使わず、保存完了後に取得し直した。カードの複製をprivateに保持し、次に通常再起動からの読込みを確認する。無音波形そのものの録音確認はまだ行っていない。


通常DuckStationを終了して同じboot08をcold bootし、複製したカードのデータ01からインターミッションへ復帰。directory2回、Pause/Resume各6回、error/active/lease/fault/trial_faultは0。保存後の再読込みも有限確認済みとなった。動画終了は引き続き未確認。

`prepare_final_skip_probe.py`はFの所有者・phase付き□入力制御だけをFinalアドレスへ移し、時計・カード・表示を混在させない診断部品を作る。Finalのmenu IDによる選択byte参照を原命令で照合し、未対応native定数があれば拒否する。Fで使った実コードのhost試験をFinalアドレスへ移してUBSanで通過し、MIPSの全GP参照と未解決symbolなしを確認。[部品識別](../manifests/final-skip-component-20261105.json)。この部品は未接続であり、戦闘スキップがゲーム内で動いたことを意味しない。


## 2026-11-05：完結編でも発生した会話の顔画像破損

第34話へ向かう会話で、顔画像と文字に別の顔atlasの断片が重なる事象を確認した。F完成版に含まれるportrait reuse guardがFinal側へ未移植だった。Final request=800760fc、show=80072d60、finish=8006cb58／table8012a454、2窓のflags=80147974を原EXEの対応で特定。record0かつ既に表示中の窓についてだけ、Fと同じ一度限りのreceiptで既存sprite/VRAMを保持する。

同じ正常な会話開始stateから同じ30回の○入力で比較した。修正前は顔atlasの断片が重なり、修正後は正常な顔と文字となった。両方のVM operandは80016243、flagsは23/01で一致。修正後のrequest19回のうち9回を再利用、10回を原処理へ渡し、receiptの残留は0。全adapterコード・hookと既存BGMコードの一致を確認。[比較記録](../manifests/final-portrait-runtime-20261105.json)。stateとスクリーンショットはprivate保持。

`driver/final/portrait.c`とbuilder／hook plannerの`--portrait`を追加。host試験は実際のproduction sourceと生成adaptationの一致を要求し、既存表示、閉じた窓、新規record、sentinel、別窓、古いreceiptを検査する。62曲＋IO＋portraitをresident09／boot09へリンク済み（49 hook）。この時点では通常起動媒体での再確認前であり、制御されたstate比較と区別する。`inject_final_skip_probe.py`は元音声コードとhookを照合したstateのコピーに診断部品だけを配置し、全体の圧縮読戻しも照合する。原本state、原媒体、F完成版は書き換えない。


## 2026-11-05：最初の完結編□スキップ実行

第34話でビギナ・ギナを移動後、ビームサーベルでベルガ・ギロスを攻撃する確認画面を取得。VM operand=80011b0f、depth=1、return=80010ff3で、静的に照合した移動後callerと一致した。□の新規入力1回を受理し、演出分岐の迂回1回、戦闘計算1回、結果反映1回でマップへ戻った。敵HPは6200→5191（1009ダメージ）、味方HP/ENは1665/31を維持。

同じ確認stateから○で通常の戦闘アニメーションを再生した対照も実行。計算前・計算後・commit前・commit後の全4 snapshot（actor/unit recordのhash、HP/EN、flags/damage）が□側と完全一致した。通常側も計算・commitは各1回。既存BGMのfault/trial_faultは0。[実行比較](../manifests/final-first-skip-runtime-20261105.json)。これは移動後の非致死1戦の診断であり、敵ターン・未移動・撃墜・特殊武器・マップ上ダメージ表示・通常起動への統合はまだ未完了。


Final固有のMAP script/metadataを使用して、ダメージ数字とHPバーを接続した。1009ダメージと反撃1380ダメージの数字・HPバーを画面で確認し、計算結果に対応するHP（敵5191、味方285）を反映した。表示callback/queueは終了時に0へ戻り、display faultは0。最初の1009ダメージ＋反撃MISSの試験では通常再生対照との全4 snapshotも一致した。一方、MISSの細い字形は崩れて見えるため、その描画確認を続ける。[表示試験](../manifests/final-display-runtime-20261105.json)。通常起動への統合前のprivate診断であり、配布版ではない。


## 2026-11-05：表示順修正と統合起動データ

MISSのUVに白／黒の必要なtexelがあることと実際のGPU packetを確認した結果、native OTがpacketを先頭へ挿入するため描画順が生成順と逆になることが原因だった。影を先に生成するとGPUでは本文の後に影を描き、細線を消していた。Final adaptationだけを本文→影の生成順へ変更した（F完成版は変更しない）。同じMISS取得stateの46 descriptorの順番だけを入れ替えた描画fixtureで、正常なMISSを確認。これは表示順だけの比較であり、新コードを通常起動した証明とは区別する。実際の生成C関数をhostで実行する`test_final_miss_descriptors.py`も追加し、reverse OTの描画順を検査。修正前を拒否し、修正後をUBSanで通過した。

resident builder／hook plannerに明示的な`--battle-skip`を追加。認証したprivate componentのsourceとMAP assetをresident内へリンクし、player/enemy/condition/calculation/commitの5 VM table slotだけを原命令照合後に接続する。MAP scriptとmetadataはsymbol参照となり、診断用8071xxxxの固定領域には依存しない。62曲＋clock/IO＋portrait＋skip/displayのresident10／boot10を生成し、BSS末尾805f2630（80600000上限まで55,760byte）で収まった。loaderは合計54 hookに境界検査を拡張し、CDDA／元データ保持と追加sectorの再読戻しを照合した。[統合識別とMISS修正記録](../manifests/final-combined-build-20261105.json)。通常起動試験を続けており、配布版にはしていない。

再現は既存62曲assetsとportrait/IOの手順に続け、`prepare_final_display_probe.py`でFinal原EXE・MAP_EFF・認証済みprompt stateからprivate componentを生成し、resident builderへ`--battle-skip PRIVATE_COMPONENT`、plannerへ`--battle-skip`を指定する。boot builder、media assemblerは既存と同じ。`inspect_final_skip_state.py --boot BOOT_DIRECTORY`で統合コードとhookを認証してからreceiptを読める。原媒体・state・抽出MAP・metadataは引き続き非公開。


統合boot10を通常DuckStation（8MiB、CPU100%）でcold bootし、カードデータ01（第33話クリア）から第34話へ進めた。起動コード・54 hook・BGM index・MAP script/metadataの一致を確認。会話の顔と文字も正常。移動後の□攻撃から敵ターンの□反撃まで4戦連続で、accepted/bypassed/calculation/commitが各4となった。非致死、敵攻撃MISS、味方撃墜を含む。撃墜時は原版の台詞を待ってからHP0を反映し、次の確認画面へ進んだ。表示callback/queue残留とdisplay faultは0。音声fault/trial_faultも0。[通常起動からの統合実行記録](../manifests/final-combined-runtime-20261105.json)。停止状態への部品注入による試験とは区別し、全マップ／特殊武器の保証とはしない。


## 試験版 SRWFF_SS_BATTLE_SKIP01_TRIAL01

[Driveフォルダー](https://drive.google.com/drive/folders/17l_xA6Am3kmicQKY81EUyo6cmTxwUwXj)へCHD入りZIPを4分割して配置。接続ツールの100MiB上限で単一ZIPは拒否されたため、90MiB単位の`.zip.001`〜`.zip.004`を使用する。4個を同じフォルダーへ保存し、`.zip.001`から展開する。先頭名が`.zip.001.zip`になった場合は末尾の余分な`.zip`を除く。同梱READMEに操作・設定・未確認項目を記載。

CHD内部checksum、再展開したrawの全byte一致、ZIP内CRCとCHD hash、分割結合時のZIP hashを確認。[配布識別](../manifests/final-battle-skip01-trial01-drive.json)。起動時の整合性検査に約1分以上かかる。全曲聴感・未移動攻撃・特殊武器・動画終了・全マップ確認は残る。62枠外の14 native cueを未使用とは断定せず、使用箇所とSS対応の調査を継続する。特にarchive68はFのタイトルファンファーレとbyte一致するが、この試験版は原版のまま。

Driveから4分割すべてを再取得し、各byte数とSHA-256がローカルと一致した。単一ZIPへの結合hashと展開CHD hashの検証も完了。アップロード完了だけで配布確認とはせず、再取得一致を配布manifestへ記録した。


## 完結編プロローグ早送りの追加

本人がBATTLE_SKIP01_TRIAL01の曲と戦闘スキップの正常動作を確認。一方、Fで実装済みだったプロローグ早送りが完結編に未移植と指摘。F完成版は維持し、Final固有のR1アダプタを追加する。

Finalの最終演出更新callは800f4a64→800f5754。専用state=801479ec、thread pointer=801479e0、held/new input=80153b5c/80153b5a、主VM待機=80191f9e、終了入力待ちthread PC=8016a651。原EXEの8thread loop、4演出更新、signal+0xa28を照合し、認証済みnewgame stateでも8thread・signal0・待ちopcode2を確認。Fと同じ追加5回上限でlocal VMと演出だけを進め、BGM・描画・入力サンプリング・終了通知は多重実行しない。R1解除、START/○優先、対象外場面、終了signal、待ちthread移行のhost試験を実コードでUBSan通過。[対応根拠](../manifests/final-prologue-contract-20261105.json)。通常起動の実測結果は以下を参照。


本人から、完結編のDuckStation識別名がF本編と同じとの追加指摘。原因は両方のSYSTEM.CNFが共通名SRWFMOD.EXEを起動していたこと。Final assemblerの標準起動名をSRWFFMOD.EXEへ変更し、期待する識別名をSRWFFMODEXEとした。元SLPS_019.24とloaderの原EXE読込み先は維持する。旧媒体のbyte再現時のみ`--legacy-shared-serial`を明示する。今回の更新版はR1追加と識別名の分離を同時に提供し、通常起動したステートheaderのserialで確認する。ゲーム別カードを利用する場合は、完結編の保存データを持つ既存カードを新しい識別名のゲームへ割り当てる。


R1追加版を通常起動した実測では、通常300 VBlankにcallback300・追加0・BGM tick300、R1保持240 VBlankにcallback238・追加1190（callbackごと合計6回）・BGM tick240となった。R1解除後256 VBlankの追加は0。R1保持で自然終了し主人公設定へ到達、さらに255 VBlank保持しても追加数は5029のままで増えない。全採用captureでBGM fault/trial_fault0。[実測記録](../manifests/final-prologue-runtime-20261105.json)。一部の診断は容量整理で退役したcueをstateが再参照し起動できなかったため除外し、メモリー内容を変えず媒体参照先だけを同一byteのCHDへ付け替えて取り直した。採用値は独立した新規F2保存で照合している。


## 更新版 SRWFF_SS_PROLOGUE01_TRIAL01

[Drive](https://drive.google.com/drive/folders/1msj0aXvfCS2spe3ZA4NOSk2O736TPq3X)。前版の62曲素材・戦闘スキップを保ち、R1プロローグ早送りとFinal固有serialを追加した。新媒体の通常起動でステートheaderと画面通知のSRWFFMODEXEを照合。既存Finalカードから第33話クリアのインターミッションへロードし、コード・55hook・assets一致、音声fault/trial_fault0を確認した。

ゲーム別カード設定の場合は完結編の保存データがある既存カードを割り当て直す。旧ステートでなく新CHDを通常起動する。Fの保存データを上書きしない。CHD内部検査、raw再展開全byte一致、ZIP CRC・内包CHD hash、4分割結合hashを照合。[配布識別](../manifests/final-prologue01-trial01-drive.json)。共有serialだった初期プロローグ診断媒体は未配布・退役済みで、今回の配布物と区別する。

配布4分割をDriveから再取得し、全てbyte数・SHA-256一致を確認した。実装commitは0362791、配布物の識別情報は上記manifestに固定する。

本人がPROLOGUE01_TRIAL01のプロローグ早送り動作を確認した。識別名の分離については本人の確認結果は未報告。
