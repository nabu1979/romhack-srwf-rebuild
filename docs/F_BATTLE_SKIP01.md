# BATTLE_SKIP01_TRIAL01

2026-11-01。REDESIGN05を基準に、戦闘直前の**新しい□押下**でアニメーションを省略し、マップ上に結果を表示する試験版。○は通常演出を維持する。移動前／移動後の自軍攻撃と、敵の攻撃に対する反撃確認を接続した。曲素材は受入済み54曲から変更していない。No.55〜60は原PS版のまま。

配布先とファイル識別情報は[配布manifest](../manifests/battle-skip01-trial01-drive.json)。分割ZIP `.zip.001`〜`.004` を同じフォルダーへ置き、ZArchiver等で `.001` から展開する。旧版ステートはコードも旧版へ戻すため、新CHDを通常起動し、ゲーム内のメモリーカードセーブから再開する。

## 実装と確認範囲

元の計算→演出省略→原MAP表示部品→元の結果確定、という経路。MAP兵器のHP適用処理は呼ばない。ゲージ、数字、MISS、反撃なし、防御、撃墜前台詞を扱い、描画taskとqueueの終了後に元の確定を一度だけ呼ぶ。詳細と先行作の参照は[F_BATTLE_SKIP.md](F_BATTLE_SKIP.md)。

- 移動前／後・敵反撃、○での通常演出、防御、回避MISS、撃墜台詞からの復帰を有限確認。[分岐の記録](../manifests/battle-skip-categories-20261101.json)。
- 撃墜はHP1にした入力、命中0は計算後の結果を差し替えた表示試験。自然発生の全条件を網羅したという意味ではない。
- 配布候補の通常起動→ゲーム内コンティニュー→移動後□攻撃では、受付／省略／元計算／元確定が各1回。敵5000→3554、自軍3500→2854。1446／646の数字と両ゲージを画面で確認し、表示fault0、callback0、pending0でマップへ復帰した。その後ゲーム内セーブも完了した。さらに配布CHDを通常起動し、そのセーブをコンティニューで読み、ボスボロットHP2854とマップ操作への復帰を確認した。
- 配布CHDから再開した後の敵反撃でも、□受付／省略／元計算／元確定が各1回、表示fault0で進行した。ただしこのrunは下記のデモ経由BGM未復帰を含み、音の正常性確認には使わない。
- 全実行コード範囲と5つのskip hook、カード対策の呼出先を保存RAMと媒体coreで照合した。単にカウンターが増えたことだけで新媒体の実行と判断していない。
- 通常DuckStation、8MiB、CPU100%。CHDのraw／overall SHA1、展開BINのSHA256、4分割ZIPから展開したCHDのSHA256を確認した。Android実機での展開・操作は未確認。

## 通常セーブ読込で見つかったBGM側の競合

スキップ統合の通常起動試験で、タイトルのコンティニューが「メモリーカードが差し込まれていません」となる問題を検出した。同じカードは原PS版では読め、スキップ追加前のREDESIGN05でも失敗した。カードの作り直しやエミュレータ変更では解決しなかった。

同一のREDESIGN05タイトル状態を使った切り分けでは、custom tickを除くと成功、IRQ側のobserverだけを除いてMAIN譜面処理を維持すると失敗した。さらに、原カード状態機械の情報取得待ち（1／3）の間だけMAINの譜面stepを保留すると成功した。これにより、通常譜面処理との競合を修正対象に絞った。割込み遮断時間やSIOイベントの取り逃がしそのものを測定・証明した結果ではない。

修正は `80211d18` の1命令を `f_card_music_step` へ向け、`80145354` が1／3の間だけ `80210744` のscore stepを呼ばないもの。native tickの投稿／消化、物理clock、IRQ observer、原カードのstatus／timeout／retry／結果は保持する。待機中の譜面進行は止まり、既存音のenvelopeは動くため、その短区間の音が従来と同一とはしない。

今回の通常起動ではカード待ちで73回保留し、状態0へ戻った後に譜面stepが再び進行した。BGM fault／trial fault0でマップと戦闘へ進んだ。accepted coreの元3680256byte内はこの4byteのみ変更し、その後ろへskip code／状態／表示素材を配置する。初期統合記録の「BGM prefix不変」はこのカード対策前の媒体だけに当てはまる。

## 再生成・確認

私有作業領域には識別済みREDESIGN05媒体・core・loader、元PS/SS素材が必要。公開repoへゲーム由来素材・ステート・生成PCMは入れない。

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/skip" --display --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$FRESH_PRIVATE/skip" --out "$FRESH_PRIVATE/media" --write-media
python tools/inspect_f_skip_media_state.py --state "$CAPTURE" \
  --core "$FRESH_PRIVATE/media/FCORE.bound.BIN" \
  --media-build "$FRESH_PRIVATE/media/build.json" \
  --music-build "$STAGE22_CORE/build.json"
```

readerはlive executable全範囲と5つのskip hook、card gateを検査し、skip／BGM／カードの観測値を返す。可変RAM全体の正しさや将来の進行を証明するものではない。入力adapterのC/UBSan検査と既存Python契約3検査も通過。

## 残件

**デモ経由の再開でBGM未復帰を検出。** 配布CHDの追加起動で、デモを経由してタイトルへ戻りコンティニューすると、マップは再開できたが、BGMはrecord56／bound0、bank pending mask2／fault1のまま。最初に撮ったタイトル復帰前の状態ですでに発生し、card gateの保留回数は0だった。メモリーカード読込対策の待機中に発生したものではない。スキップ追加前の同操作対照は未実施なので、新旧共通の不具合と断定しない。通常起動から直接コンティニューした別runではBGMが復帰し、□攻撃・保存まで確認済み。次はbank1のnative所有情報と保留中identityの食い違いを追う。試験時はタイトルから直接コンティニューし、デモ経由で無音になったら通常起動し直す。

未分類の特殊結果は通常演出を保持する。表示を開始した後の所有権・不変条件違反ではdiagnostic holdが残るため、特殊能力・全戦闘に対する停止なしを保証した版ではない。全シナリオの資源／報酬／イベント対照、取消／再選択と連続実行の拡充、長時間、Androidの受入は継続する。未対応BGM No.55〜60と残る音量差も別件として保持する。

## 本人からの追加報告

顔グラフィックの欠落、場面切替時のBGM冒頭の欠落感、長い待機が報告された。[後続調査と未配布の修正候補](F_TRANSITIONS_20261101.md)を参照。このページの配布物は変更していない。
