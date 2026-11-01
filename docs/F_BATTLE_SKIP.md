# F戦闘スキップ：実装開始

2026-11-01。本人はREDESIGN05の変換済み曲を暫定受入し、主作業を戦闘スキップへ変更した。未対応No.55〜60と音量差は残件として保持する。基準は54曲版REDESIGN05、通常DuckStation・8MiB・CPU100%。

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
