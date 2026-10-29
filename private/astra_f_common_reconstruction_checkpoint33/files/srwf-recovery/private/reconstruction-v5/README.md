# F 共通処理の再構成と全登録回帰（2026-10-29）

## 目的と境界

SS版 **F 全BGM登録**を PS版 **F** の独自SPUドライバで扱う。3曲デモを完成条件にしない。通常の DuckStation、既承認の8MiB RAM設定を維持し、エミュレータ改造・XAストリーミングを導入しない。F完結編は今回の対象外。

SS65はBGM登録数で、重複を除いた曲名数ではない。PS Fは非空60キュー。正式PS/SS対応は未採用。SS31が「正調 ミオのじょんがら節」、PS14への以前の配置は甲児の技術試験スロットであり、同曲対応の根拠ではない。

以前のv5に対する本人の「試聴した。良いのでこのまま進めて」はその試聴版の受入として保持する。今回のコード再実装、全65件、F完結編、未解決DSP/LFOの受入へ拡張しない。外部保存待ちだった92ファイルは現workspaceに無く、**バイト一致復元したとは扱わない**。

## 復旧できたもの

- Git main `11aa48f1be83cddcd5585bd24e0b612d1bf746a1` の95/43/24 checkpointと必要参照を、Git blob SHA1と各保存manifestのSHA256で復旧。旧source/lockは不変。
- 原本 `BGM.BIN` と `SDDRVS.TSK` を本人Driveからローカルへ復旧し、保存済みSHA256と一致。原本・派生楽曲データはここで外部配布しない。
- 保存済みruntimeは5 lifecycleケースのgoldenと一致（ASan/UBSan）。指定Zig binaryもSHA256一致し、変更前MIPS-Iのサイズ・ABI・symbol closureがgoldenと一致。
- 原本のみから65 profiles、126 first/steady streams、51 VAB、268,911 layer notesを再生成。元RR0 lowering12 / profile拒否10テストも通過。

### 再生成の正直な差分

旧「全1,186ファイル完全一致」の判定は、14 DSP拒否登録では一致、生成成功51登録では不一致となった。成功時 `compile-report.json` が `Path.iterdir()` の順序を保存するため、ファイルシステム依存の報告順序が有力要因。ただし旧51 report本文が無いため、旧版との差がそれだけだったとは断定しない。

別の独立照合では、62元sample cache、65最終sample hash、65 source metadata、全65 descriptor、stream assembly（パス正規化）が保存goldenに一致した。新canonical candidateは、その再生成から **report.files のメンバー順だけ**を正規化し、他の全ファイルはバイト不変として新しいmanifestを付けたもの。旧full-cache guardを緩めたり、失敗を旧PASSへ書き換えたりしない。

## 新たに再実装した共通処理

`src/common_player_v2.c/.h` の `lp2_callback()` は、呼出側が明示した1～9個の既存score stepを、ひとつのnative callback・ひとつのsample時刻の中で処理する。

1. 最初のstepの前だけ全voice値をrefresh。
2. 後続stepもclock単調性とpool時刻を検証し、所有権reapを実施。
3. NoteOn、CC、bend、KeyOff、割当直前／直後のreapは旧経路を保持。イベントに伴う値計算を省略しない。
4. callbackをまたぐ値cacheを持たず、同時刻の次callback、pause、停止、曲世代の切替を誤って省略しない。
5. 再入guard、失敗時cancel、未解決native所有権のpin保持を維持。旧 `lp2_step()` も互換のまま残す。

このAPI自体はtempo、score、waveform、gain curve、callback周波数、IRQ、Flushを選ばない。呼出元に正しいstep数とsample時刻を渡す責任がある。新500Hz IRQは追加していない。

### 検証

- `run_tests.py`：既存5 lifecycleケースと新12差分ケース。ASan/UBSan下で旧反復stepと新callback方式の順序付きmusical callback、player/native/LFO/lease状態が一致。
- 1/8/9step、24voice、CC1/7/10/11、bend/program、release tail、foreign ABA、loop/nonloop、wrap、pause、同時刻別callback、再入、再開始、budget/Close/native不確実失敗を確認。24voice合成試験のcurrent値評価は3,432→360回。実機の命令数・時間ではない。
- `build_mips.py`：MIPS-I object closure、未解決外部symbolなし。以前のload-delay問題を再導入しないよう `-mllvm -disable-mips-delay-filler` を明示。
- `src/native_entry_shims.S` と `test_abi.py`：10入口、incoming SP mod8=0/4、成功／失敗戻り値の60ケース。実リンクされたveneer命令をload/branch-delay対応モデルで実行し、C側SP8byte整列、元SP/GP復元、native stack home不変、load hazard0。calleeは明示stubであり、ゲーム全体の入口・hookの接続完了ではない。
- `catalog-tests/`：SS31 Mioを含む全65登録でfirst＋steady1巡、非loop4件のgate drain、65 pause/resume・stop/closeを完了。最終試験は既存nominal fraction `44100/(88*60)` の8/9stepと735sample/callbackを用い、269,186 native onsets、3,911,010 source steps、468,322 callbacksを新旧比較。musical event順、native onset順、同値反復を除く値更新順、各callbackと最終状態は差分0。apply回数だけ93,322,667→11,508,532（87.668%削減）。ASan/UBSan clean。CPU時間・実機負荷・聴感一致とは別。

## 残る共通ゲート

1. **全65 shared-driver回帰はhostで完了**：新candidate identityでfirst＋steady1巡、非loop drain、pause/stop/close、イベント順・値変化・状態が旧反復方式と一致した。これはhostモデルで、実SPUの競合や聴感合格ではない。
2. **native入口統合**：旧record0の正本入口は復旧済み。最新共通entry/fade/loaderへの統合を再構成し、step cadence・physical sample clock・所有権・GP/SP/load delayを最終リンク命令で確かめる。今回のveneer単体成功を代用しない。
3. **live DSP**：14登録 `10,18,23,32,35,40,41,45,46,49,52,53,54,62` のbus2/4は未解決。未読bus0の証明と混同せず、bus1 EON近似をbus2/4へ無断拡大しない。
4. **極端LFO**：record14の約172Hz square pitch LFOは60Hz更新ではaliasする。callback重複計算削減はこの音質問題を解決しない。owned pitch-edge更新の共通解を、KON/allocator/global Flushから分離して評価する。新IRQはこの段階で有効化しない。
5. **条件付きsample/EG**：record7 high-key、8 zero-LEA、61 pingpong、9 RR0の既存candidate制約を保持。record9の735/1470sample条件とforce-stop品質は実測済みに変更しない。
6. **正式cue対応**：PS F60キューとSS65登録の客観的score根拠を再収集する。曲番号で同一視せず、曖昧な候補は未採用として残す。

全65のhost処理が通っても、51 VAB／14 effect拒否、実ゲーム接続、cue対応、音の品質は別列で管理する。Mioの旧v007受入を新共通driverの受入に転用せず、意味のある共通差分をまとめて検証する。

## 保存境界

このstageの外部保存は未実施。以前の92-file manifestとは別identityである。ソース・有限の検証結果・復旧参照だけをpositive allowlistにする。`generated-*`、canonical candidateのcache/descriptors、原本、派生音楽、binary/object、音声、媒体、RAM captureを丸ごと保存しない。

## 次回の復旧

`restore_sources.py` は新checkpointのpositive payloadと `RESTORE_SOURCE_MAP.json` に記録したmain11aa48fの117参照を、外部保持したcheckpoint manifest SHA256で検証してfresh workspaceへ戻す。ネットワーク取得や原本コピーはしない。

本人のSS F原本2ファイルを正規pathへ置いた後、`restore_frozen_candidate.py` を使う。`frozen-catalog-authority/` に保存するmanifestと有限の自作batch reportだけを復旧根拠にし、楽曲データは原本から新規生成する。未ソート旧reportのbefore hash／過去実測秒数を新しい実行に偽装しない。新実行のbatch reportは別保存し、canonical最終1,186ファイルと再生成auditには凍結済みSHA256との完全一致を要求する。

```sh
python srwf-recovery/private/reconstruction-v5/restore_frozen_candidate.py \
  --manifest-sha256 2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab \
  --out /absolute/fresh/private-candidate-restore --jobs 4
```

上記出力の `candidate/` をstage内の `canonical-candidate-v3/` として復旧してから、`catalog-tests/run.py` のfresh outputで全曲回帰を実行する。既存destinationは上書きしない。`--generated` を明示した既存原本再生成workspaceの再利用も可能だが、原本・source・最終全ファイル・auditの検証は省略しない。

原本2ファイルのみを入力するfresh復旧も実行済み。新canonical全1,186ファイルと独立auditが凍結済みhashに一致し、元RR0 12/10テストも通過した。別の最小rootでも、新source payload＋既公開117参照だけからruntime/converterの旧source lockを再検証し、原本2個を別途置いてhost12差分＋5lifecycle、MIPS closure、ABI60ケース、admission18ケースを再実行できた。原本・cache・生成物をcheckpointに混ぜる必要はない。
