# F42 読込み・頻繁な停止の原因調査

2026-10-31。本人は対象を `CANDIDATE42_TRIAL01` と明示。曲数拡大を中断し、通常DuckStation・8MiB・CPU100%でゲームとして成立するかの調査を優先する。現状は受入不可。旧22版の停止セーブを42版の原因証明として使わない。

## 確認できたこと

42版のbuild manifestに記載された88ソースのSHA-256と未結合coreを照合した。配布coreは `3eb123e9f7b8c35c8225e4b32a790a770656494a46f1340a1325b2b7a65fdbad`。ゲーム媒体の変更や追加の曲切替総当たりは行っていない。

### 1. 音源解放の防御が、復帰不能な待ちを作る条件がある

組込み元 `stop-failure-02/quiet-fix/generation-guard/rr0_bank_generations.c` は、音源識別情報の不一致、または native close 後の確認失敗で `failed=1` にする。その銀行の `pending_mask` は残り、後続serviceは `failed` を見て再処理しない。公開APIにその状態の復旧経路はない。

`native-switch-04/final/src/rr0_main_pump.c` は `rbg_pending()` が非zeroならblockedを返す。組込み `main-pump-03/queue-gate/src/rr0_main_pump.S` はそのとき元のBGM MAIN処理を呼ばない。各関数が短時間でreturnしても、音楽コマンド処理は永続的に進めなくなり得る。

[限定したCテスト](../driver/test_f_bank_wait.c)を実際の42版の銀行管理ソースで実行した。正常対照は解放成功。一度だけnative closeを失敗させ、依存先を正常に戻して100回serviceを回しても再closeせずpending=2。識別情報を一時的に変え、元へ戻した例でもpending=2が残った。コードの終了条件と一致する。

**これは復帰経路のない設計条件の実証であり、本人環境でその条件が発生した証明ではない。** 発音中の音源を強制解放したり、フラグだけ消す修正は行わない。所有権確認を維持しながら失敗時の進行を設計する必要がある。

### 2. 再生開始に重複した全楽譜検査がある

`srwf_psf_play_impl → lpr_start → lp2_start` の成功経路では、選択検査が `validate_one` を呼ぶ。その中の `sfl_open`、`slc_start_source` の `checked` と `groups_ok`、さらに実際の開始時の `slc_start_source` が同じ全イベントを再走査する。group付き通常入力は各streamを最低7回解析し、silent-event配列があれば追加の走査がある。音色profileも選択検査と2回のbindで再検査する。

実際に結合されたcoreのstream headerから計数：SS36はfirst 6,839、steady 6,134イベント、最低90,811回のイベント解析。SS25は63,483回、SS26は60,193回。**これは命令数・CPU時間・待ち時間の測定ではない。遅さの主因と断定しない。** 起動時にも検査済みだが、RAM上データの不変性を維持する設計なしに検査を削除しない。

この走査の前には明示的な割り込み再許可がある。ただし呼出し時からマスク済みなら条件付きleaveは実行されないので、実際の呼出し文脈は別に確認が必要。

### 3. CD待ちとの因果関係はまだない

以前の22版ユーザーセーブはnative CD load slot=0x87、load stage=1、解放pending=0、trial/player fault=0だった。読込み開始との差は1,157フレーム。42版の今回の停止とは版も状態も同一ではない。

42版の既存No49正常再生セーブを、[新しい待機状態抽出器](../tools/inspect_f42_wait.py)で再確認した。record46、bound1、busy0、player/trial fault0、load stage0、queue0、bank pending0、bank faults0、解放4回成功。Flush 6,462回に対してpoll 13,375回。全区間平均は約2.07回であり、「毎回4,096回pollしている」とする説明はこの記録に反する。平均値は短いピークを否定しない。

## 次の判別を一つに絞る

本人へ、42版の停止時ステートを1個Drive経由で依頼済み。曲番号と保存までの経過時間は分かる範囲で添付してもらう。媒体やCPU設定を変えたり、セーブを再開する前に読む。

- 解放pendingがあれば、銀行failed/producer_faultと現在の声・KOFF・世代を突き合わせ、解除できない具体条件を確認する。
- native load stage/slotが待機中なら、CD request/callback/割り込み状態を確認する。タイムアウト短縮を修正とはしない。
- 初期化中なら、開始入口・検査終了・再生boundの3点でguest時間を計測し、CD転送と演算時間を分離する。

先に状態を分類し、その分類の仮説を区別する一変数試験だけを行う。音楽割り込み負荷とCD処理の干渉は未確定仮説として残す。以前のランダムPC採取は偏りがあり、原因認定に使わない。復帰不能待ちの解消と切替時間の内訳が示せるまでは曲数を増やした配布を再開しない。

## 再現

原本・core・セーブは非公開領域に保持する。以下は元データやRAMを出力せず、カウンタ・ハッシュ・イベント数だけを出す。

```sh
python tools/audit_f_loading.py --workspace PRIVATE_ROOT --build PRIVATE_ROOT/srwf-recovery/private/short42-build
python tools/inspect_f42_wait.py --state PRIVATE_STATE --core PRIVATE_BOUND_CORE --build PRIVATE_BUILD_JSON
```

抽出器はv92の既存42版正常セーブで確認。v82は以前の22版で確認済みのRAM構造に基づくが、42版Androidの実ファイルは未入手。未知versionや版・サイズ・コード照合不一致なら中止する。一枚のセーブから永続停止とは断定しない。

現段階では**現在の42版がゲームとして安定して成立するとは言えない**。移植方式そのものが不可能という結論にも至っていない。今回の変更は診断コードと記録のみで、修正版媒体ではない。
