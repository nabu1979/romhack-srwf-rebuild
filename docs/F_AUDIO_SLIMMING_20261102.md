# F：対応対象の区切りと演奏処理の整理

MUSIC57_TRIAL01を基準とする。本人は、使用箇所が見つからない旧No.56を無視してよいと指示した。旧No.56（PS archive55／要求66）は未使用候補として能動的な調査・移植の対象から外す。原本データと過去の記録は保持し、サウンドテストへ戻さない。未使用を全経路で証明したという意味ではない。旧No.57/58も本人確認済みの本編未使用データとして対象外。

これにより、現時点で使用が確認された対応対象の追加移植は一区切り。57項目は、独自BGM演奏56ルートと原版SEQ/VAB機能を使うSSファンファーレ1ルートからなる。既存曲の暫定受入と、新ファンファーレの有限検証の範囲は従来記録を継承する。

## 原版との比較処理は何をしているか

**原版の曲と変換曲の音符・音声を毎フレーム比較している構成ではない。** `srwf_psf_play_impl`と`srwf_psf_all_key_off_impl`が、ロード済みSEQ先頭の28 byteを調べて再生経路を決める。`sr_resolve`は独自曲マーカー、版、ID、チェック値を検査する。独自BGMの元SEQはENDだけの文脈で、元の譜面処理を走らせずMAIN側の独自演奏を進める。二つの曲を同時に演奏して結果を比較する負荷はない。

別に、`resident_bank.c`の`identity()`が、起動時に控えた登録曲の管理情報と現在の情報を全件照合している。これは**原版楽曲との比較ではなく、residentデータの整合確認**。呼出元は選曲解決と選択済み曲の開始前検証で、通常の発音callbackから毎回呼ぶ経路ではない。同じ開始で再度全件を調べるため、固定構成では重複を減らす候補になる。

## 整理できる余地

|対象|判断|
|---|---|
|80曲分のresident管理領域|独自曲は56件。現行MIPS ELFの`storage`は86080 byte。実使用数に合わせる候補。削減量・配置変更は再リンクして検証する|
|選曲時の全登録管理情報の繰返し照合|起動時の全体検証と、選択曲の検証へ責務を分ける候補。未選択曲の破損を発見する時点が変わるため、単なる無条件削除にはしない|
|初期のミオ用legacy試作分岐|現行56ルートと区別。`legacy_start/step/stop`は失敗を返すダミー。参照とリンク結果を確かめた上でF固定構成から省く候補|
|原版SEQ/VAB経路|新ファンファーレが使用するため維持。未変換の通常BGMが残っているためではない|
|SPU発音・voice割当・音源転送・音量制御|独自BGM、SE、ボイスにも関係する共通基盤。元の譜面再生と区別して維持|
|停止・fade・bank解放・時計の条件確認|過去の無音・異音・停止・早送りへの修正を含む。全曲の素材置換だけを理由に削らない|

「全曲変換後の構成に固定して整理する」ことには価値がある。ただし、振分け分岐を取り除くだけで戦闘全体が大幅に軽くなる根拠はない。まず管理領域と選曲時の重複検証を対象にし、処理時間・コード量・RAM量を基準版と分けて測る。常時負荷の改善は、必要なら発音・音量更新等の実測から扱う。

[ソース・symbol監査](../manifests/audio-slimming-audit-20261102.json)は上記の着手前記録。本人は「大幅な高速化は期待しない。不具合が減ればよい」として実施を許可した。以下がその後の実装。

## SLIM01：初期試作playerをFの実行構成から除外

MUSIC57_TRIAL01を基準に、使われていない旧playerの開始・更新処理を削除した。現行の`lp2_start`/callbackだけを接続し、旧playerの`lp_start`、`lp_start_resident`、`lp_step`と、失敗を返すだけだった`legacy_start/step/stop`の6 symbolがリンク後に存在しないことを検査する。旧playerへの参照が残ればリンクで失敗する。

起動時の曲登録は現行V2 policyに限定。共有停止ヘルパー`lp_stop`内でも、V2以外の選択やnative binding欠落を、そのヘルパーのcallback実行前に拒否し、所有情報を勝手に解放しない。これらは誤接続を早く検出するための変更であり、正常な選曲で旧経路へ入っていた不具合を新たに発見したという意味ではない。

全件の管理情報照合、80件の管理領域、共有構造体のABIは維持した。今回は照合削減・RAM削減を行わない。既知の停止・fade・bank解放・発音保護・MAIN時計処理も変更していない。旧汎用ヘッダーとmarkerの判定規則は互換のため保持し、原版SEQ/VABの機能はタイトル音声・SE等のため残す。

変更したresident Cソースは`common_entry.c`、`common_player_v2.c`、`layer_player.c`、`resident_bank.c`の4ファイル。コード領域は114176→111680 byte、**2496 byte減**。BSSは117136 byteで同じ。全曲素材、BGM.BIN、57項目のメニュー内容はMUSIC57と同一。減量後もskip componentの固定配置を維持するため、媒体内の結合coreのサイズは変わらない。

コードの再配置に伴い、戦闘スキップ／カード待ち／時計処理からBGMを呼ぶ位置も更新した。呼出先はELFのsymbolから取得し、三つの接続命令は関数範囲・呼出命令・成功Play直前の`bound=1`を照合して一意に決める。アドレスを旧版の定数のまま使わない。新旧skip componentで変わったのは参照先アドレスを含む12命令だけで、symbol配置と原版側hookは同じ。

期待する効果は、使わないplayerを今後の変更対象から除き、旧経路への誤接続をビルド時または開始前に検出すること。**実際の不具合発生率の低下や速度向上は測定していない。** 現状で受入済みの正常動作を維持する、小範囲の整理とする。

## 検証と配布

- 同じ17条件のV2停止・一時停止・解放失敗・stale generationの結果とcallback順序を新旧で照合。UBSanで一致。解放失敗時のpin保持と、close失敗後の再試行も確認。
- 専用版ではlegacy callbackがNULLでも初期化でき、V2以外やnative欠落を停止callback前に拒否する。
- 通常DuckStation・8MiB・CPU100%で通常起動し、新コード全域と原版側58 hookの一致を確認。古いステートの注入は行わない。
- 同じ起動からサウンドテスト1→2→3→4→10→20→37→56→57→自然終了→56→停止→再開を確認。13時点で演奏状況、bank待ち、読込queue、エラー、SPU発音状態を検査する。
- 原版ドライバを使うNo.57は1声で再生し、終了後に独自BGMへ戻れることを確認する。

サウンドテストの■は音量fadeによる停止で、独自BGMのbindingは保持される。停止時の音量0/0・可聴voice0、再開時127/127・発音再開を検査した。bindingが0になることを停止条件とはしない。

[ホスト検証・差分](../manifests/slim01-validation-20261102.json)、[実行時の13時点](../manifests/slim01-runtime-20261102.json)、[配布物の識別情報](../manifests/slim01-trial01-drive.json)。配布名は`SRWF_F_SS_SLIM01_TRIAL01`。CHDを4分割ZIPへ格納する。全戦闘・長時間・Android聴感を今回新たに受入済みとはしない。

## 再現

私有原本と復元済みworkspaceが必要。MUSIC57のrawがローカルにない場合は[配布済みZIP](https://drive.google.com/drive/folders/1TWY7hr6HX8RY_xyGedg0FBvxlHjWutoL)からCHDを展開し、chdmanでrawに戻す。基準媒体のbuild.json・core・CUEと組み合わせる。公開repoには媒体・譜面・PCM・ステートを置かない。

```sh
PRIVATE="$RESTORED/srwf-recovery/private"
python tools/build_rebuild_stage1.py --workspace "$RESTORED" \
  --baseline "$PRIVATE/menu56-build" --out "$PRIVATE/rebuild-stage25-core01" \
  --async-bank --compile-prepared --async-rr0 --fast-stop --bounded-queue \
  --scope-bank --retire-release --fade-tails --single-voice --voice-index \
  --main-ticks --protect-pending-keyon --protect-active-keyon --f-v2-only \
  --asset-variant "$PRIVATE/no10-sample5-density4-20261101/asset-variant.json" \
  --checked-dsp2 "$PRIVATE/family-pack-work/dsp2-solution/candidate-stage/recheck-20261101"
python tools/test_f_v2_only.py --workspace "$RESTORED" \
  --baseline "$PRIVATE/rebuild-stage24-core01" \
  --build "$PRIVATE/rebuild-stage25-core01" --out "$FRESH_PRIVATE/host"
python tools/build_f_skip_input_probe.py --workspace "$RESTORED" \
  --state "$PROMPT_STATE" --out "$FRESH_PRIVATE/skip" \
  --display --display-packets --portrait-reuse --song-clock --main-yield \
  --fastmem --prologue --base 0x805c0000 \
  --bgm-build "$PRIVATE/rebuild-stage25-core01"
python tools/assemble_f_slim_candidate.py --workspace "$RESTORED" \
  --baseline "$MUSIC57_MEDIA" --music-build "$PRIVATE/rebuild-stage25-core01" \
  --skip "$FRESH_PRIVATE/skip" --out "$FRESH_PRIVATE/media"
python tools/verify_f_slim_runtime.py --media "$FRESH_PRIVATE/media" \
  --music-build "$PRIVATE/rebuild-stage25-core01/build.json" \
  --states "$PRIVATE_CAPTURE_DIR" --out "$FRESH_PRIVATE/runtime.json"
```

`PROMPT_STATE`は従来と同じSHA256 `1ad48b2f28ae99c5a011c9d345dc143e3a84ada8e7c61c600e586af73107f72f`。MAP素材と原版hookのpreimage確認に使い、このモードでは注入ステートを出力しない。実行検証用の13ステートは、上記順序を新媒体の通常起動から操作し、検証scriptのtag名で採取する。ステートの発音状態は連続音声の聴感検査の代用ではない。
