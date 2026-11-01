# BATTLE_SKIP03_TRIAL01：再生中のテンポ低下を修正

2026-11-01。[Drive配布フォルダー](https://drive.google.com/drive/folders/189EPAwlq69rfe3-JM3dkTVvr_IP-G-jc)。本人はBATTLE_SKIP02で顔非表示と曲冒頭の早送りが直った一方、画面全般で曲がもたつくと報告し、主に曲のテンポが遅くなると補足した。**02の時間管理が再生中にも譜面の時間を保留していたことを、同じ戦闘デモの比較で確認し、適用を再生開始時だけへ限定した。** 曲素材54曲・顔対策・□戦闘スキップは維持する。

`.zip.001`〜`.004` を同じフォルダーへ置き、ZArchiver等で `.001` から展開する。通常DuckStation、RAM 8MiB、CPU100%。**旧ステートはコードを旧版へ戻すため、新CHDを通常起動し、ゲーム内のメモリーカードセーブを使う。** [配布ファイルとhash](../manifests/battle-skip03-trial01-drive.json)／[実行・比較manifest](../manifests/battle-skip03-runtime-20261101.json)。

## 原因と今回の変更

02の `fresh_ticks` はMAINの消化待ちが4回を超えるたび、現在の1回だけ譜面を進め、残りは物理時計だけ進めた。新曲の冒頭へ古い時間を持ち込む問題は防いだが、既に演奏中の曲でも5回以上の遅れを繰り返すと、その時間だけテンポが落ちる。4回という一度の処理予算を、譜面の時間を捨てる条件に使ったことが誤りだった。

03の `song_clock` は、成功したPlayの `lpr_set_bound(1)` 呼出しで印を付け、**その後の最初のtick取得だけ**開始前の蓄積を除く。再生中は全tickを従来の最大4回／hookの予算で消化する。同じ曲の再スタートも新しいPlayとして扱い、失敗したbindやunbindでは印を付けない。割込みへ譜面処理を戻したり、一度の処理予算を増やしたりしていない。

`--song-clock` と `--fresh-ticks` は排他。旧オプションは旧版の再生成用に残す。今回の媒体は `--display --portrait-reuse --song-clock --base 0x80584000`。accepted BGM coreの元領域の変更はカード対策・tick取得・成功bind呼出しの計12byte。native hookは顔対策を含む51、wrapperは3724/4096byte。core SHA256 `125f86bdeb210742f6c1a5fa6bc685ef06f9c5daf761cc97c7062ded523c719a`。

## 同じデモでの比較

既存のGetterデモ開始状態から前回のbank traceだけを認証して除去し、音源・演奏位置・ゲーム状態を保った対照を作った。02／03へ同じtick観測を追加。原本や素材の差し替え、時間伸縮、局所ゲイン補正はしていない。

02では同じrecord17がboundのまま、待ち6〜9回を8回観測し、計50回＝約0.833秒分の譜面進行を失った。03では再生中の時間を保ち、次の進行になった。

|観測窓|02の経過／譜面進行|03の経過／譜面進行|
|---|---:|---:|
|約10秒|600 VSync／9.249秒|601 VSync／10.015秒|
|約20秒|1201 VSync／19.266秒|1201 VSync／20.017秒|
|約30秒|1801 VSync／29.182秒|1800 VSync／30.000秒|

VSync/60による公称時間と譜面stepの比較で、host実時間・聴感・全曲合格の主張ではない。譜面1stepは約2ms。両側に計測コストがある。trace満杯後のデータは比較に使わない。

本人の顔欠落直前状態から会話を2回送る試験も行った。03で上下の顔を確認し、523 native tickに対して523 score callbackを保持。ただし**この会話区間は02でも523/523**で、テンポ低下の再現例には数えない。

## 冒頭の早送りと長い待機は別に評価

以前117回の持越しを確認したrecord49→38の遷移で、03は最初の取得時の118 tickから117を除いた。新曲の1秒後は1.002秒、2秒後は2.001秒の譜面進行で、冒頭の早送りを防いだ。

**一方、その保存点から新曲処理開始までは1366 VSync≒22.77秒。02の763≒12.72秒より長い。** 旧01の1365≒22.75秒に近く、02のように再生中の時間を捨てる短縮は維持していない。これは同一の計測付き遷移であり、原PS版の総ロード時間比較ではない。今回の修正をロード時間改善や、全ての処理停止の解決とはしない。次は遷移中の旧曲処理・BGM queue・資源退役の待ちを個別に測り、再生中の譜面時間を捨てる方法で短縮しない。

## 通常媒体と検査

- 新CHDを旧ステートなしで起動し、タイトル・サウンドテスト1→2→停止→2再開を確認。コード範囲・全宣言hook・resident gateを媒体とRAMで照合。各観測点でBGM fault0、bank pending0/fault0。
- 同じrecord53の停止→再開でも開始カウンターが6→7へ増え、曲番号の変化だけに依存していないことを確認。
- C/UBSanで、再生中の5 tick間隔を60回繰り返すと03は300/300 callbackを保持し、02の対照は60/300になること、最初の117 tick、失敗bind、unbind、同曲再開、empty poll、32bit wrap、処理予算4を検査。
- 既存の顔／skip C/UBSan、Python契約3検査を通過。旧オプションで02のskip imageをbyte一致再生成。公開のデモ準備手順と遷移probeも試験入力・imageにbyte一致。
- CHDのraw/overall SHA1、再展開BINのSHA256、分割ZIPから展開したCHDのSHA256を照合。Drive上6ファイルの名前・サイズ・親folder一致。connectorはremote checksumを返さない。

Android実機・長時間・全戦闘・全会話・聴感の本人確認は未完了。デモ→タイトル→コンティニューで見つかった既知のbank待ちも未解決。通常起動後はタイトルから直接コンティニューする。No.55〜60は原PS版のまま。

## 再生成・追試

識別済み私有媒体・元素材・元ステートが必要。公開repoへ原音・生成PCM・媒体・ステートは置かない。

```sh
cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all \
  driver/rebuild/song_clock.c driver/rebuild/fresh_ticks.c driver/rebuild/test_song_clock.c \
  -o "$PRIVATE/test-song-clock"
"$PRIVATE/test-song-clock"

python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/skip" --display --portrait-reuse --song-clock --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$FRESH_PRIVATE/skip" --out "$FRESH_PRIVATE/media" --write-media

# 同一デモの対照・候補。入力hashはスクリプトとmanifestで固定。
python tools/prepare_f_clock_demo.py --state "$STATES/stage22-bank-trace02-intro.private.sav" \
  --bank-probe "$OLD_BANK_TRACE" --from-package "$SKIP02_PACKAGE" \
  --to-package "$FRESH_PRIVATE/media" --music-build "$STAGE22_CORE/build.json" \
  --out "$FRESH_PRIVATE/paired"
python tools/probe_f_transition_ticks.py --workspace "$RESTORED_WORKSPACE" \
  --state "$FRESH_PRIVATE/paired/candidate.sav" --package "$FRESH_PRIVATE/media" \
  --music-build "$STAGE22_CORE/build.json" --out "$FRESH_PRIVATE/trace"
# control.savはSKIP02_PACKAGEを指定して同じ観測を作る。
# 通常DuckStation 8MiB/CPU100%でinput.savを動かし、記録を保存。
python tools/analyze_f_transition_ticks.py --state "$CAPTURE" --probe "$FRESH_PRIVATE/trace" --record 17
```

冒頭の固定遷移は `prepare_f_transition_candidate.py`、顔の固定状態は `prepare_f_portrait_candidate.py` で組み込み、実行前後は `compare_f_song_clock.py` で認証・比較する。有限の観測であり、別曲／pause／restartが区間内にないことは操作記録と併せて判断する。
