# F戦闘スキップ：BATTLE_SKIP01試験版

2026-11-01。本人はREDESIGN05の変換済み曲を暫定受入し、主作業を戦闘スキップへ変更した。未対応No.55〜60と音量差は残件として保持する。基準は54曲版REDESIGN05、通常DuckStation・8MiB・CPU100%。

自軍の移動前／移動後と反撃の□入力、原MAPゲージ／数字を接続。防御、MISS、撃墜台詞を含む経路を確認した。[BATTLE_SKIP01_TRIAL01](F_BATTLE_SKIP01.md)を媒体へ組込み、通常起動からセーブ読込・□戦闘・ゲーム内保存を確認。下記は実装過程の履歴。最新の確認範囲と残件は試験版の記録を参照。

## 参照と実装境界

[第3次の完成版](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)、[移植手順](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/PORTING_PROCEDURE.md)、[resident](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/resident/README.md)、input_pair_native.py・commit_wrapper.py、[表示](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/chd-native-resumption/display/README.md)、[MAP兵器の処理境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/linux-native/ps1-map-weapon-flow-20261020/REPORT.md)を確認した。

採る構造は「元入力・計算→演出省略→表示→元結果確定」。計算・HP/EN/弾数・報酬を表示側へコピーしない。MAP兵器全体の再実行はHP適用と撃破の二重実行になるため、ゲージ／数字の表示部品と所有期間を分離する。第3次の定数・メモリ配置はFへ転記しない。FのBGM residentと表示用コード・状態の配置も独立に検査する。

## F原本で確認した接続候補

原EXE SHA256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`。

|項目|F側アドレス|
|---|---|
|main VM dispatcher / table|8006834c / 80127bc0|
|現在operand pointer|80145410|
|89 subtable|8012be0c|
|89/04 / 89/05 entry|800940d8 / 800957a8|
|81 map effect subtable|8012bf2c|
|D0/02 condition|800c1354|
|計算script / 演出分岐 / 合流|80011b50 / 80011b56 / 80011b65|
|結果確定script|80011be6|

Fの原scriptは89/04の直後にD0/02を呼び、F0分岐が演出側の区間を飛び越えて合流する。F0の相対offset基準は11b58、03の基準は11b57であり、同じ合流点への変換は単にopcodeだけを替えるものではない。各handlerの副作用・全特殊ケースをこの表だけで証明したとはしない。

媒体にはMAP_EFF.BIN（LBA13006、19964byte）、M_DEAD.BIN（LBA71133、8990byte）が存在。素材は非公開領域に抽出済み。表示root、queue/renderer退役、原HP適用との境界は接続前の調査対象。

## 有限診断プローブ

`tools/probe_f_battle_skip.py` は、識別したREDESIGN05の敵反撃確認ステートの**コピーだけ**で演出分岐を固定省略する。4byte窓の変更で計算・共通後処理のscriptは保持。配布パッチでも完成スキップ機能でもない。□入力・所有権・ゲージ／数字表示・全戦闘判定はまだ含まない。

```sh
python tools/probe_f_battle_skip.py --exe "$ORIGINAL_F_EXE" \
  --state "$STATES/stage22-normal-next-attack.private.sav" \
  --output "$FRESH_PRIVATE/no-animation.sav" --report "$FRESH_REPORT.json"
python tools/test_f_battle_skip_contract.py
```

EXEと元ステートをhash固定し、別版や既存出力を拒否。出力先はパス要素にprivateを含める。[診断識別情報](../manifests/battle-skip-probe-20261101.json)。手元の元媒体・元ステートを変更せず、入力／表示を接続する前の経路確認に限定する。

次の実装対象は、正規最終確認の新しい□押下と取消時の無効化、計算結果の攻守・recipient固定、表示専用のMAP部品と退役確認、元結果確定への一度だけの復帰。通常攻撃・移動後・敵反撃、回避・防御・命中0・致死、連続と通常戦闘対照を段階的に確認する。新スキップCHDはまだ配布していない。

### 最初の実ゲーム対照

同じ元ステート（ガラダK7対ボスボロットの反撃確認）を通常版と分岐省略コピーで実行。診断側は約11秒の保存点で次のダブラスM2確認へ到達、HP2093/3500・EN80/80・気力102。通常側は11秒点で演出中、46秒点で同じ次敵確認と同じ表示値になった。診断側もSS14のBGMがbound=1、保存点でplayer/trial fault・MAIN未消化・割当失敗0。計算結果の可視部分と進行は一致した。

時間は操作スクリプトの待機値でありフレーム精密計測ではない。全raw HP・弾数・報酬・RNG・撃破／イベント・commit回数の一致は未検査。表示部品は未接続なので、この診断を完成版とはしない。最初の起動は環境のlibrary-path警告で止まったため棄却し、警告を閉じてから再実行した。観測後のemulator終了timeoutはプロセスを終了して片付けた。これをゲーム内freezeとして数えない。

## □入力を接続した反撃確認プローブ

`driver/skip/f_skip_probe.c` をMIPS-Iへコンパイルし、識別した同一ステートの別コピーへ接続した。条件分岐を常時変更する前のプローブと違い、原scriptは変更せず、51/01・D0/02・89/04・89/05の4つの関数表だけを診断用wrapperへ向ける。

反撃確認operand 80011a4e、VM深さ6、末尾return 800174ad、menu11の先頭項目とsynthetic inputなしを検査。確認中にmapped held inputの解放を観測してから、mapped held/repeatが□単独のときだけ受付ける。元51/01を一度呼ぶ間だけmapped repeatを○へ置換し、復元する。次の確認sampleでは古いpendingを破棄する。D0/02の元処理を保持したまま、operand 80011b53と捕捉した6語のcall prefixが一致する一回だけ元condition bitを変更する。結果確定を独自に計算しない。

[実行結果](../manifests/battle-skip-input-20261101.json)。□側は受付1・省略1・元計算1・元確定1で、次の敵確認へ戻った。○側は受付0・省略0、11秒点で演出中、46秒点で元計算1・元確定1。同じHP2093/3500・EN80/80・気力102を表示した。CのUBSan試験では押しっぱなし・同時押し・別menu項目・prefix各語の変更・gate再呼出し・次promptへ戻った後の○・原関数の呼出し数を確認した。モデルの原関数はstubであり実ゲームの代替ではない。

```sh
cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined \
  -fno-sanitize-recover=all driver/skip/test_f_skip_probe.c -o "$PRIVATE/test-input"
"$PRIVATE/test-input"
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-normal-next-attack.private.sav" \
  --out "$FRESH_PRIVATE/input-build"
```

公開builderから再生成したMIPS imageは最初の実行imageとbyte一致。配置80700000はこの固定ステートでの診断領域で、空きゼロだったことを一般的な所有期間の証明にしない。CHD loaderへ未接続。通常攻撃／移動後攻撃の入力受付はまだ含まない。

F側表示候補はMAP_EFF+12ba（数字）、+1521（ゲージ）。FB/04=80064704、FB/05=800647c4、FB/0c=800654b4、FB/0d=80065708を原本で照合した。ゲージ初期化はactor table *801451c4とeffect actor 8014e874から原HPを読み、delta 8014e870と描画scratchへ展開する。この原HP読取りがあるため、確定後に同じ部品を呼ぶだけでは二重に減ったゲージを示す恐れがある。元確定前の表示、描画task/queue、metadata/palette/packet復元の接続が次の作業であり、まだ画面表示の完成を主張しない。

## 自軍入力・原MAPゲージ／数字の実ゲーム接続

[追加の実行記録](../manifests/battle-skip-display-20261101.json)。移動後の最終確認はoperand `80011ac3`、depth1、return `80010f58`。移動前は同じoperandでreturn `80011040`。実際に双方の画面から捕捉し、52/00へ別adapterを追加した。□単独の新しい押下時だけ元52/00が読むheld値を○へ一時置換し、直後に戻す。別caller・押しっぱなし・同時押しには適用しない。

**結果確定はgateより一段深い。** 89/05 operand `80011be7` では、捕捉したprefixの後ろに原return `80011b8b` が追加される。自軍depth2、反撃depth7。この追加frameまで検査して表示中のVMを待機させ、表示退役後に原89/05を一度だけ呼ぶ。計算前後／確定前後のactor・raw unit・結果16byteを私有領域へ記録するようにした。Fのactor IDには70・71等が存在し、64未満という初期の診断上限は誤りだった。100行のnative tableに合わせて修正した。初期のvalid=0記録は完全なraw照合に使用しない。

`driver/skip/f_skip_display.c` は原MAP_EFFのゲージroot+1521、数字root+12baを再利用する。原本scriptはprivate領域でのみ配置。inactiveな64個のtask pool、metadata、palette、描画globalを退避し、ownedなrootと子taskの退役、pending queue空を確認して復元する。計算結果16byteとraw unitが表示中に不変であることも検査。MAP側のHP適用81/06や撃破処理全体は呼ばない。

- 移動後：□受付1・省略1・元計算1・元確定1。実画面で敵に1446、自軍に646と両HPゲージを表示し、資金+0／経験値+19からマップへ復帰。raw HPは敵5000→3554、自軍3500→2854、ENは60／80のまま。
- 反撃：表示を挟んで次の敵確認へ到達。受付・省略・計算・確定は各1、display fault0、終了後callback0・pending0。raw HPは敵5000→4019、自軍2730→2093。
- 移動前：入力adapterのみの実行で各1、raw HPは敵3045→2027、自軍660→20。表示込みの移動前試験は別項目として残す。

別々の操作タイミングでは原作の乱数結果が変わるため、異なる実行のダメージ値をそのまま一致条件にしない。今回のraw観測はその実行自身の計算結果と確定後の一致であり、全報酬・全RNG・全イベントの同一性試験ではない。

### 表示開始時の停止を修正

最初の表示buildでは、コンパイラが `80701898: addiu gp,zero,0x37` を生成し、原作が固定用途に使うGPを破壊して停止した。Zigの `-###` 出力で、`-mno-abicalls` が作る `+noabicalls` の後ろにCPU featureの `-noabicalls` が追加されることを確認。Zig自身のCPU指定を **`mips1+noabicalls`** に変更した。GPの一時使用が消え、同じ表示経路が完了した。今後はリンク後の実行sectionにGP参照があればbuilderが拒否する。回帰試験には実際の不正命令を使う。単にフラグ名を追加しただけで直ったとは判定しない。

### 再現と現在の境界

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/display-build" --display
python tools/inspect_f_skip_state.py --state "$PRIVATE_CAPTURE" \
  --build "$FRESH_PRIVATE/display-build/build.json"
```

builderは識別済みの3ステートだけを許可。MAP_EFFは`$RESTORED_WORKSPACE/../battle-skip/private/MAP_EFF.BIN`、描画metadataはそのステートの原VRAM cacheから抽出し、双方のhashを固定照合する。metadataや画像を公開repoには含めない。移動前の入力ステートは、連続実行後の捕捉から既知の診断関数表・80700000の診断imageだけを除去したコピーであり、配布物やユーザーの原本ではない。

`--pause-before-commit` は結果確定直前を調べるための**意図的な診断待機**で、通常buildでは0。`--base 0x80584000` は既存BGM image末尾の後ろへ連結するためのリンク候補。まだ媒体のcold boot・領域所有期間を確認した配布版ではない。

この段階の表示は通常武器同士の非致死命中に限定し、missの文字表示は未実装だった。以下の追加実装で範囲を拡張した。activeな描画所有権違反では診断待機し、未知のtaskを消して続行しない。この挙動を完成品の停止対策とはしない。

## 防御・MISS・撃墜への拡張

[記録と識別情報](../manifests/battle-skip-categories-20261101.json)。通常DuckStation、8MiB、CPU100%で実行。通常武器に加え、相手の反撃不能FB・防御FC・回避FDを分類し、防御／回避の結果flagを正規化した。命中0とHPに達する致死ダメージも受付ける。一次攻撃で撃墜した場合の反撃ダメージ抑止は原89/05に任せ、表示側だけ反撃の数字を省く。未知の分類・身代わり等は元演出を保持する。

MISSは自作3×5文字と影を、元数字atlasの白／黒の短い線で組み立てる。新しいVRAM領域や画像アップロードは使用しない。46個の連結descriptorを表示期間だけ借り、退役後に元644byteを戻す。MAP部品の座標scratch `80145554/58` も復元対象へ追加した。数字・ゲージ・MISSの所有するstreamを識別し、次の側へ進む前に退役を待つ。

|確認|入力・条件|結果|
|---|---|---|
|防御|原メニューで防御を選択後、最終確認□|318表示、HP2730→2412、反撃なし。受付・省略・計算・確定各1|
|回避MISS|上記に続く敵で原メニューの回避を選択後□|元計算がMISS。マップにMISS表示、HP2412のまま。累計各2|
|移動前攻撃|保存した正規最終確認から□|両側のゲージ／数字、HP3045→2027と660→20、各1、マップ復帰|
|通常○|表示を組み込んだ敵確認で○|受付・省略0、原計算・確定各1、display未起動、通常戦闘完了|
|撃墜|試験コピーの受け手HPだけ2730→1にして、元計算から□|原撃墜台詞、表示、HP1→0、原撃破後へ進行。確定1。相手HP5000は反撃計算値981があっても減らない|
|命中0表示|計算後の結果と表示要求を0へ替えた人工対照|両側に0の数字を表示、HP5000/1を保持、確定1。原作で自然発生した命中0の証拠ではない|

各表示完了点でdisplay fault0、callback0、pending0。防御とMISSは結果を書き換えていない実ゲーム入力。撃墜は**初期HPだけを変えた条件試験**、命中0は**表示検証用の人工結果**であり、同じ証拠強度には扱わない。全報酬・RNG・弾数・イベントの一致をこの表だけで主張しない。

### 撃墜台詞が要求を消していた不具合

元scriptは89/05より前に撃墜台詞を開く。初期adapterは、その台詞が52/00を呼ぶと「別caller」としてphase3を消し、表示を通らず結果確定へ進んでいた。既に演出を省略したphase3では入力adapterを素通しし、要求を元89/05まで維持するよう修正。台詞中の□を○へ置き換えない。実ゲームの撃墜経路で修正を確認し、ホスト回帰試験にも台詞operandを追加した。

人工対照は入力hash・全変更箇所・出力hashをmanifestに保存した。次の再生用ツールは識別済みステートの私有コピーしか変更しない。

```sh
python tools/replay_f_skip_fixture.py --state "$CATEGORIES04/input.sav" \
  --manifest manifests/battle-skip-categories-20261101.json --case lethal \
  --output "$FRESH_PRIVATE/lethal.sav"
python tools/replay_f_skip_fixture.py --state "$STATES/stage22-skip-lethal04-dialogue.private.sav" \
  --manifest manifests/battle-skip-categories-20261101.json --case zero \
  --output "$FRESH_PRIVATE/zero.sav"
```

## 受入済みBGMを保持した起動統合

`tools/assemble_f_skip_candidate.py` を追加。REDESIGN05のbound core **3,680,256byteを一字も変えず**、末尾の後ろ `80584000` にskipを連結する。原MAP scriptは`80588000`、metadataは`8058d000`。合成coreは3,725,312byteで既存4MiB loader容量内。BGMの元init entryを維持し、48hook（従来43＋今回5）、wrapper3,688/4,096byte。原媒体・core・loader sourceをhash固定し、ISO extent、EDC/ECC、生成後の全sector読戻しを検査する。小さいpackageだけの生成とraw媒体生成を分離した。

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/integrated-code" --display --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$FRESH_PRIVATE/integrated-code" --out "$FRESH_PRIVATE/media" --write-media
```

初期統合候補はステートを使わず起動し、タイトル到達とRAM上の全実行section／5hook／SetMem8を照合した。これは防御・MISS追加前の`integration-core02`。最新分岐コードの`integration-core04`はsmall packageまで生成済み。**旧版ステートを新媒体に読み込むとRAMとhookも旧版に戻るため、媒体組込みの試験にはならない。**

起動からゲーム内セーブ読込への通し試験は未完。この作業環境では新規作成した私有メモリーカードがタイトルのコンティニューで未挿入と判定され、PerGameTitle／Shared設定でも同じだった。同じカード・Shared設定を原版媒体で読み込むとターン2のマップへ到達した。カード破損ではなく、次にスキップ追加前のREDESIGN05と対照する。新CHDの配布完了や通常セーブ対応の確認済みとはしない。

残る作業は、この起動・読込経路の切り分け、最新コードの媒体化と実行、未分類の特殊戦闘、取消／再選択を含む連続試験、原報酬・資源・イベントの対照、active fault時の復帰方針、長時間確認。その後CHDをAndroid向けZIPにし、Driveへ配置する。未対応BGM No.55〜60は別の残件として保持する。

## BATTLE_SKIP01の媒体化・通常セーブ対応

上記の読込問題はスキップ追加前のREDESIGN05でも再現した。原PS版／custom tick除去／IRQ observerだけ除去／カード待ち中のMAIN譜面step保留を比較し、最後の条件で解消。accepted core内は呼出1命令（4byte）のみ変更した。新媒体の通常起動からコンティニュー、移動後□攻撃、1446／646表示、各1回の元計算・確定、マップ復帰、ゲーム内保存まで確認した。[修正・再現手順・配布範囲](F_BATTLE_SKIP01.md)／[実行manifest](../manifests/battle-skip01-runtime-20261101.json)。前節の「未完」はその初期媒体時点の履歴。
