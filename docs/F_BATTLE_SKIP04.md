# BATTLE_SKIP04_TRIAL01：場面遷移中の演奏停止とMAP演出の待ち

2026-11-01。[Drive配布フォルダー](https://drive.google.com/drive/folders/19Efbm_9RKlCvMMG_Audzh9Y95EEmyY7p)。03で戦闘中のテンポが直ったとの本人確認を維持し、戦闘終了後の停止→早送り、キャラクター選択への遷移、リアル系第1話の敵出現時の負荷に対応する。54曲の素材、顔再利用対策、□戦闘スキップは変更しない。

通常DuckStation・RAM 8MiB・CPU100%。`.zip.001`〜`.004`を同じ場所に置き、ZArchiver等で`.001`から展開する。旧ステートは旧コードまで復元するため、新CHDから通常起動し、ゲーム内メモリーカードセーブを使う。[配布識別情報](../manifests/battle-skip04-trial01-drive.json)／[実測manifest](../manifests/battle-skip04-runtime-20261101.json)。

## 原因と変更

03は成功したPlay直後だけ開始前のtickを除き、再生中の譜面時間を保持する。そのため通常のテンポ低下は解消したが、MAINのBGM pumpが呼ばれない読込み・描画待機では、開始後にもtickが蓄積し、復帰後にまとめて進んでいた。開始時の対策だけでは覆えない。

加えて、停止中のPC標本でBIOSのbyte単位memcpy/memsetと元画像展開ループを確認した。CD完了待ちだけでなく、大量のメモリコピー・消去中にもMAINの演奏処理が呼ばれない。BIOS本体を変更せず、次の2点を追加した。

- **待機中の協調処理**：原VSync入口の待機・時刻照会で、最大1回／VSync、従来の最大4 callbackを処理する。初期化済み・bound・busyなし・faultなしの場合に限定。native exclusionが既に有効なら処理せず、割込み／部分更新中から譜面を呼ばない。再入防止付き。CD/BGM queue、bankの所有権・退役処理は従来のまま。
- **メモリ処理の短縮**：FのBIOS memcpy/memset呼出し入口を置換。元のcached 2MiB RAM内だけ、整列済み部分をword単位で処理する。異なるalignmentや端数はbyte処理、他のアドレス領域は元BIOSへ戻す。signed length、戻り値、前向きコピーでの重なりを維持。ここから音楽処理を呼ばず、部分更新中への再入を増やさない。

遅れを一律に捨てる02の方式には戻していない。曲素材、音量、CPU設定、エミュレータ本体は変更しない。

## 同じ状態からの比較

|観測した区間|03／元処理|04|
|---|---:|---:|
|通常戦闘→マップ復帰を含む区間の最大callback間隔|170 VSync ≒2.83秒|5 VSync ≒0.083秒|
|従来の固定マップ読込み区間の最大callback間隔|145 VSync ≒2.42秒|5 VSync ≒0.083秒|
|同じ固定読込み状態→新曲の最初の処理|1366 VSync ≒22.77秒|1026 VSync ≒17.10秒|
|リアル系第1話の同じMAP演出区間|271 VSync ≒4.52秒|191 VSync ≒3.18秒|
|同じ第1話試験の最大未消化tick数|10|1|

固定読込み状態には既に約310 tickの古い負債がある。この17.10秒は全ロード時間の保証でも、原PS版からの増減でもない。待機処理だけの中間候補では最大停止26 VSyncが残り、メモリ処理の短縮後に5まで減った。

通常戦闘の比較は、stage22のボスボロット被弾中の同じ保存点から03／04のコードを導入し、同じrecord14のままマップへ戻る区間を追ったもの。04の譜面進行は600 VSyncで10.001秒、1200で20.001秒。新曲record38への固定遷移でも60 VSyncで1.000秒、120で1.999秒、600で9.999秒。音の全成分を録音比較した結果ではない。

第1話は本人の補足「リアル系の最初のステージ」に合わせ、同じ会話状態・同じ入力列で比較した。比較対象は同じlive music/game stateを保ち、VSync追加処理を外し元のbyteコピーを使う対照。MAP演出入口 `801c0012` から元シナリオ復帰 `8019204b` までを測り、入力待ち時間を除いた。敵表示への到達は画面で確認。**この短縮を全画面のFPS保証や処理落ちの完全解消とは扱わない。**

計測は通常DuckStation、8MiB、CPU100%。VSync/60は公称ゲーム内時間。PC標本はcritical-section syscall直後を指す場合があり、CPU占有率の測定ではない。満杯になったtraceは以後の情報を含まない。

## 実装と検査

`--display --portrait-reuse --song-clock --main-yield --fastmem --base 0x80584000`で生成。accepted BGM coreの元領域は従来の3 callsite・12byteだけを変更。native hook57、wrapper3796/4096byte、core3725312byte。元BGM素材・他ファイルのextentは維持する。

- メモリ処理はalignment、長さ、前後の重なり、境界、null、負の長さ、BIOS fallbackをbyte実装と比較し、C/UBSanを通過。
- 待機処理はbusy／fault／unbound、割込み禁止状態、再入、同一フレームの大量poll、frame wrap、4 callbackの予算をC/UBSanで検査。
- 同じ移動後最終確認状態から□を実行。受付・省略・元計算・元確定が各1回、表示fault0、BGM fault0、bank pending/fault0で復帰。固定状態試験であり、今回全種類のスキップを再走査したという意味ではない。
- 既存の顔・skipのC/UBSanとPython契約3検査を通過。新オプションなしの03 imageはbyte一致再生成。
- 通常戦闘の固定入力を公開ツールで再生成し、試験入力とbyte一致。
- 新CHDを旧ステートなしで起動し、戦闘デモ→タイトル→新規ゲーム→キャラクター選択に到達。全code範囲・native hook・resident gateを媒体とRAMで照合。各観測点はBGM／bank fault0、bank pending0。キャラ選択でrecord33 bound1、未消化0、追加待機serviceが観測した最大負債は起動から4 tick。これは冒頭音声の全成分比較ではない。
- CHD内部SHA1、CHD再展開BINのSHA256、分割ZIPの検査と展開CHDのSHA256を照合。Drive上6ファイルの名前・サイズ・親folderも読戻し一致。connectorはremote digestを返さない。

core SHA256 `982650041356ad033c09704c4de4efa58f263ac7250832c0eefb4d7be1f7c79b`。
CHD SHA256 `d80aae71bc5ab2c52ca5906f22b995f0105afb8b3f2c541b130012384a8d5309`。

## 再生成・追試

元素材・媒体・識別されたステートは非公開領域が必要。公開repoにはコード・数値記録だけを置く。

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$PRIVATE/skip" --display --portrait-reuse --song-clock --main-yield --fastmem --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED" \
  --skip "$PRIVATE/skip" --out "$PRIVATE/media" --write-media
python tools/prepare_f_battle_clock.py \
  --state "$STATES/stage22-normal-battle-a.private.sav" --baseline "$STAGE22_MEDIA" \
  --package "$PRIVATE/media" --music-build "$STAGE22_CORE/build.json" --out "$PRIVATE/battle.sav"
python tools/probe_f_transition_ticks.py --workspace "$RESTORED" \
  --state "$PRIVATE/battle.sav" --package "$PRIVATE/media" \
  --music-build "$STAGE22_CORE/build.json" --out "$PRIVATE/battle-trace"
# 通常DuckStationでinput.savから進め、CAPTUREへ保存。
python tools/analyze_f_transition_ticks.py --probe "$PRIVATE/battle-trace" --state "$CAPTURE" --record 14
```

リアル系第1話の同じ対照／候補は`prepare_f_main_yield_cases.py`で再生成できる。source-packageは`--main-yield`のみの中間候補、target-packageは`--main-yield --fastmem`の最終候補。識別済み入力は `stage22-mainyield-real-before-enemies04.private.sav`。この2入力も実測用とbyte一致した。PC probeを追加し、harnessのREADY直後に○を30回（押下0.08秒／間隔0.25秒）、8秒待って保存する。同一入力待ちのため、命令列は起動前からstdinへ渡す。

固定マップ遷移には`prepare_f_transition_candidate.py`、PC/VMの観測には`probe_f_main_pc.py`／`analyze_f_main_pc.py`を用いる。通常媒体の状態は`inspect_f_transition_state.py`でcore全code範囲・native hook・resident gateを照合する。計測付き状態はその追加hookを別途認証する。

## 残件

短い演奏の実行揺れと読込み待ちは残る。全キャンペーン・全場面・Android聴感は未確認。デモ→タイトル→コンティニューで以前検出した別のbank待ちは今回の解決対象ではなく、継続調査。No.55〜60は原PS版のまま。03での「戦闘中テンポ改善」の本人受入を、04の全場面受入へ拡張しない。
