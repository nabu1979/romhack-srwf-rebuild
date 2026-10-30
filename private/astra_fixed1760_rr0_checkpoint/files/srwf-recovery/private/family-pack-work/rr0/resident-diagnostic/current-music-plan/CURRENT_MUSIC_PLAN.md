# F全曲へ進むための現在地と次の小範囲

2026-10-30。**実装開始・採用・repo保存の指示ではなく、root確認用の計画。**
最新remote `main:docs/MUSIC_STATUS.md`（blob `0a5f3657…7905`）を読み、
その後のローカル検証を分けて整理した。65は登録数であり、正式同定済みの
65曲という意味ではない。F完結編は後段。既存105ファイルの保存承認待ちは
変更せず、この計画や新しいsnapshotの保存承認へ拡張しない。

## 1. 数え方を混ぜない

| 軸 | 現在 |
|---|---|
| 共通変換／再生モデル | 65登録のホスト比較・native初期化モデルを検証済み。全曲の実ゲーム音質受入ではない |
| 既定VAB admission | **51許可／14拒否を維持**。許可はasset候補判定であり51曲の受入ではない |
| 有限実ゲームの代表 | 7/8/9/14/61の5系統。14の旧60Hz経路には既知alias。別診断10 DSP2も条件付き |
| 最新RR0 | shared adapter/Flush消費証拠/force・bank寿命/MAIN進行を実装。media05で9の自然解放→fade→再Play→native No17切替を有限確認 |
| 全Fの受入 | 正式PS/SS対応、全曲・loop・遷移・戦闘voice/SE・資源寿命・音質は未完了 |

機械的な再集計は `census.py/json`。first/loop両方の到達noteを対象にし、
音源・score・microprogram本体は出力せず、登録ID・分類・件数・hashだけ保存した。
これは固定first/loop到達metadataの集計であり、任意のgame側program/control
書換え経路や全audio受入まで証明するものではない。

### 51許可内の共通profile系統（この表だけ相互排他的）

| profile flags | 件数 | 登録 |
|---|---:|---|
| base EG / base LFO |16|0,17,27,30,31,33,37,38,39,43,44,48,55,60,61,64|
| extended EG / base LFO |11|7,8,9,22,26,36,47,51,56,58,63|
| base EG / extended LFO |16|2,3,5,12,13,14,15,16,19,20,21,25,34,42,50,57|
| extended EG / extended LFO |8|1,4,6,11,24,28,29,59|

これらのflagは既存decoderとの比較用分類であり、baseでもSSとの完全一致を
意味しない。active LFOは61登録に存在する。metadata上で基本周波数が30Hzを
超えるのは14のregion13（約172Hz）だけだが、他の波形・高調波・cadenceの
品質が自動的に保証されるわけではない。7の高音sample、8/61のping-pong等の
sample変換、velocity、bus1のbinary EON近似は別の重なる評価軸。

### 14拒否の内訳

- live bus2: **10のみ**。gain-matrix/dry診断は実行済みだが既定は拒否のまま。
- live bus4: **18,23,32,35,40,41,45,46,49,52,53,54,62**。未審査のeffect bus。
- bus4のfull EXB hashは4群。最大は **40/41/45/46/52/53/54の7登録**、
  次が18/32/35/62の4登録、23と49が各1。共通hashは共有意味解析の入口に
  なるが、score/mixer/input上限・時刻条件まで共有する証拠ではない。

## 2. RR0は「共有実装あり、証明書は9だけ」

今回の新経路はoriginal source durationを保ち、musical gate後も正当なnative
ownerを保持する。通常Flushのexact KON消費、保守的8sample、own ENDXを確認
して既存owned Stopへ進む。forceはENDXを待たず所有権付きでStopし、bankの
unpin/freeには別途KOFF消費・quiet証拠を必要とする。pause/cancel/Stop/Close、
foreign再割当、MAINでのみfree、同じqueued commandの保持を共有部品で扱う。
新IRQ／追加Flush／新timer所有はない。通常F+指定DuckStation/CPU100/8MiBの
明示domainであり、任意cheat/host書換えや実機同等性の証明ではない。

ただし接続は `record==9`、`rra_record9_regions[2]` 等に固定されている。
有効な証明書は **9のregion0/9、2つのsample/key/pitch tupleだけ**。
source形状、非loop ADPCM終端、sample bytes、元stream、ADSR1=0x0CFF /
ADSR2=0x5FC0と明示force policyを照合する。任意ADSRやloop/noiseへ同名の
capabilityを付けてよいわけではない。read-only quiet証明のENVX/age例外も
native tail書込み権限を拡大していない。

**65登録の到達RR=0は9のこの2regionだけ。追加で適用すべきRR0登録は0。**
したがって「残りRR0曲をもう1曲仕上げる」という次課題は存在しない。
将来の新登録には正しいADSR/sample証明を独立生成する必要があるが、現時点で
適格曲数を増やすために証明条件を緩める理由はない。

## 3. media01–05を同じ「失敗」と呼ばない

| 媒体 | 何が分かったか／扱い |
|---|---|
|01|100 source steps付近でfault。native Flushがrecord+6へ現在ENVXを書くため、post-Stop read-only証明の不変条件が過剰だった。exact linked再現と限定修正・回帰あり。書込み権限の比較は緩めていない|
|02|自然RR0消費153/解放137/errors0まで実再生。その後Stop操作期にfault。合法なSE再割当で古いtail証明が失われる機構を再現し、epoch変化はWAIT、現在ownerのOFF+quietでのみhazardを解消。GUIの2回Stopそのものを原因と断定しない|
|03|fade正常、同曲rePlayでdeferred保持。IRQはfree禁止なのにregular MAINに進行hookがなく、API ingress後にcleanupが進まない欠落をlinked再現。MAIN pumpとqueue保持を追加|
|04|同曲gen2再Playは成功。次native cueは有限timeout。dirty0等の元画像のaddress provenanceが回収不能。原因未確定であり、03と同じ原因・新feature不足とは扱わない|
|05|**動作条件を変えないOWN診断追加**。原本BGM bytesは04と同じ。実画像と安定even/tagを保存し、9の自然解放・fade・gen2再Play・旧bank解放・native No17状態へ進んだ。04の原因が確定した／全件修復したとは言わない|

media05の最終probeはclosed/unpinned=2、旧gen2のdirty/tracked/force=0、
RRA pin/failed/unknown=0、errors0。実際のlast-blockedはgen2/force0x400で、
その後に解消した。native状態81、queue/load-stage0、custom_active0、bound0、
custom source_steps不変、lpr ticksとMAIN framesが次区間で+803。**有限native
path進行と寿命の確認であり、No17 PCM/聴感品質の受入ではない。**

新profileの再設定、live guest面がCUAで不可視、AX pause表示と実際の停止が
一致しない操作、入力focus未成立はsource故障とは別。rootが残り有限操作を
明示し、実座標Pause/Continueと公式guest PNGで確認した。初期時間窓は当初通り
の厳密合格ではない。新probeのgeneric_pending/nativebusyにも初回1word転記ずれ
があり、原PNGから0/1へ訂正した。過去PNGを捏造・上書きしていない。

## 4. 固定phrase14とDSP2を条件付きのまま正しく前進させる

- **14 fixed1760**: A/B/Cのnative KeyOn→正しいsample/start/pitch→direct KON→
  短いSPU進行を別の中断runで観測。standalone比較は時間変動スペクトルの
  alias修理を支持する一方、帯域・softness・phaseのtradeoffあり。混合録音だけ
  では寄与や音質改善を確定できない。full gate/release、SE/voice共存、loop/
  再Play、資源断片化、意味のある対照試聴は残る。旧fast-clock案は未採用。
- **10 DSP2**: semantic/input-bound証明とmatrix/dryの有限native比較は存在する。
  悪化した比較数値を残す。全dispatch/KOFFの±4410 source-sample等の時刻条件、
  unchanged routing/mixerとforeign inputなし等は物理的成立が未確定。byte同一
  だから別登録へ上限を流用する、bus4をdry/matrixとみなす、51/14を緩める、
  という採用はしない。

詳しくは独立Terraレビュー `conditional-effects-review.md`。

## 5. rootへ提案する「次の小範囲」—まだ実装しない

### 推奨する1つのintegration単位

**RR0をもう1曲追加するのでなく、certificate-driven共通catalog経路へ整理する。**

1. 9固定のbind/2region loopを、生成されたsong-capability registry参照に置換。
   当初registryには9の現在の2tupleだけを入れ、他64登録はcapabilityなし。
   未知・欠落・重複・不正record/sample/ADSR/certificateはfail-closed。
   full identity/region/pitch/sample/lifetime/generationを保持。source duration・ADPCM・
   音色・tempo/LFO・51/14・original native Flush/free権限を変えない。
2. private opt-in共通65候補に接続し、普通の7/8/61などでは旧経路のonset/
   control/Stop/Closeを変えないこと、14/DSP2を誤ってadmitしないことを検査。
   9には既存full SVL/sample/force/held-bankのnegative testsを再使用。
3. 同一source群のhost65 regressionとcompact native lifecycleを通す。full65
   長いinitの漫然反復ではなくobject/data identity差分で必要性を判断する。
   新媒体・実GUI・production adoptionは別の具体的gateにする。

これは1曲向け特例をcommon機構へ戻す小さな統合であり、**新たに許可曲が増える
作業ではない**。恒久的な9専用分岐や2つ目のtimer/IRQを増やさないことが成果。
registry一般化だけをF全曲の完成と呼ばない。
すでに共通経路へ取り込めるなら機械的refactor自体を目的化せず、短く済ませる。
大きな検証cycleを再び9だけへ使うのではなく、次のcoverage調査へ進む。

### その次に曲数へ効く小さな調査（上記とは別scope）

最大bus4群7登録の **固定programのreadset/state/transfer意味の共通監査** を
行い、共有できるsemantic証明と、登録ごとに再計算すべきscore/mixer/input/
時刻・資源上限を分離する。まず「共通証明できる／拒否を維持する」を1つ
返すdata-only段階。未知stateful effectをmatrixと仮定するfeature実装はしない。
この群に足場があるなら7登録へ進めるため、9だけの追加磨きより全Fへ効く。
同一hashでもfeedback/delay/state初期化、external SE入力、native共存と品質は
別gateであり、DSP2のmemoryless行列を流用しない。

全Fの別軸として正式PS/SS対応を確定し、既存SoundTest53項目の経路を保つ。
一覧外7件の案は統合・実ゲーム未確認のまま、曲作業後に扱う。65登録をそのまま
65新titleとして表示しない。battle voice/SEとnormal game遷移も最後まで必要。

## 保存・次回渡し方

source-only新snapshotはGUI終了・baseline復帰後にhashを固定する。原本、sample/
score arrays、音声、PNG、BIN/CUE/CHD、ELF/objects、full準備contract（原index
640byteを含む）は除外。既存105-file承認待ちへ混ぜず、publicationしない。
今後の本人向け実媒体は本人の最新指示どおり **CHD、各part<=100MiBの分割file
だけをDriveへ**。毎回notebook/manifestを追加uploadしない。内部hash検証は保持。
既に別途承認済みのmedia05 BIN配布をこの指示で無断再作成しない。次の実成果物は
usable trial outcomeと具体的scopeをrootが決めてから。
