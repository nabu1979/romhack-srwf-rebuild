# F 音楽ランタイムの再設計（2026-10-31）

ユーザーの「全面改変」指示に基づく作業記録。42候補版を安定版とする判断は撤回済み。曲数追加より、通常のDuckStation・8MiB RAM・CPU100%でゲームが進むことを優先する。**実装・統合試験中。配布版の全フリーズ解消や戦闘性能の合格はまだ宣言しない。**

## 比較基準の回収

Drive上のミオv006をmanifestの分割hash、結合ZIP、CHD hashで照合し、非公開領域に復元した。保存ソースからv006/v007のFCORE全体がbyte一致するところまで復元済み。

- v006 CHD SHA256: `21f7ac9efe7885e747b16d592850f87619caed80948dc89fbfe2c0dee0d9b539`
- v006 FCORE（45,056 bytes）: `eae3ae608af8be25a9eacc98123a0868d35cd75f9965481a8ed3a70142dda6cc`
- v007 FCORE（45,056 bytes）: `0c182d5388d6539936c2f2fa05346c69beab8acf1e4450cc2d6325c420f86cc1`

旧版は設計・負荷の比較基準。旧版の代表戦闘での受入を、新しい42曲版の受入に流用しない。

## 実装した変更

1. 楽譜・音色・演奏初期状態の詳細検査をビルド側へ移動。ゲーム内の起動時全曲走査と選曲時の再走査を除く。媒体検査、範囲・識別情報の確認は残す。初期状態は検査済みの不変データからコピーする。
2. 音源時計の8/9回呼出しを、イベント・ゲート終了・テンポ境界のない区間だけまとめて進める方式へ変更。時間伸縮や音符削減ではない。境界では元の処理を実行する。
3. 汎用bankとrecord9専用処理のSPU同期待ちを廃止。元のFlushで送ったON/OFFを記録し、次回Flush入口で1回観測する。送信時の世代・serialと所有権を照合する。OFFの消費、経過時間、ENVX0などの解放条件は残す。
4. 通常の音符終了と、曲全体のStopを分離。明示的Stopでは、自分が現在所有する声と、再割当てされていない解放済みの声だけ、Releaseを速める。通常演奏のADSRは変更しない。音源bankを早期にfreeする処理ではない。
5. 追加のbank管理は、実際に移植曲を再生したbankに限定する。元のPS曲だけに使うbankは元のCloseを通し、成功した解放後に世代・履歴を更新する。移植bankも保留もない間は追加Flush監視を実行しない。
6. 保留bankによるBGMコマンドの受付停止を120 MAINフレームに制限。期限後も不確かなbankは保持し、既存のOpenHead失敗経路を通せるようにする。待機期限を「解放済み」の証明にしない。失敗した選曲は無音になり得る。完全な自動復旧は未実装。

公開実装は `driver/rebuild/` と `tools/build_rebuild_stage1.py`。スクリプト名のstage1は初期の比較段階名で、フラグにより後続段階も生成する。生成媒体は毎回別ディレクトリで識別する。古い診断版のステートを異なるcoreへ差し替えて試験しない。

## 今回得た具体的な停止待ちの証拠

stage3診断版を通常DuckStationで起動し、タイトルからオプションへ進めた時の保存状態：

- 再生record49は停止済み、player fault=0、bank producer fault=0、poll=0。
- BGM queue=3、bank1 close pending。旧MAIN gateが後続コマンドを保留。
- 当該bankの全24声はOFF serialがON serialより新しく、nativeの稼働・ピッチ・自動更新フラグは停止状態。
- quiescence clockは3,216 sample相当の下限を既に得ているが、voice 1/3/8/15/22の直前Flush時ENVXが1783/3074/1783/3074/3302と残存。
- その5声のADSR2はすべてRelease shift14・exponential。音符の長い余韻を曲切替でも待つ設計になっていた。

この証拠を受けて明示的Stopの高速Releaseを追加した。診断版状態のSHA256は `1d7619b802eee3bc79358117feba9d29441526ff0aad3623fa37eb8eaaf1d99c`。これは新診断版で観測した機構の説明であり、本人提供のF42状態（pending=0）と同一原因と断定しない。

## 検証と限界

- 元F42の88ソースのhashを照合してから構築。
- 全42曲で旧時計と新時計を2ループ境界まで比較（非ループ曲は終了まで）。各callbackの演奏イベント件数/hashと時計の全フィールドを照合。検査済み初期状態も一致。UBSanで合格。
- 比較したsource steps 2,573,155のうち2,334,624（90.73%）は境界のないまとめ処理が可能だった。**CPU負荷90.73%削減やFPS改善を意味しない。**
- 汎用bank：遅延したOFF確認、未消費MMIO、古い世代、再発音、ON/OFF同時の解放拒否を合成fixtureで確認。
- record9：24声の遅延ON確認・未消費・所有権失効・Release待ち・ENVX非zeroの保持を確認。高速Stopは失効した世代への書込みを拒否する。
- queue deadline：期限前後、保留継続、再開、frame wrapを確認。
- stage3でロゴ・タイトルの進行とrecord49演奏を実ゲーム状態から確認。poll=0を確認。後続統合版のSound Test・戦闘性能は別途確認する。

合成MMIO試験は実SPUの時間保証ではない。最終coreの切替・音の継続・SE/ボイス共存・ゲーム進行を確認し、ミオ基準との負荷比較が済むまで安定版にはしない。

## 後続の実ゲーム確認

stage6統合版でタイトル→オプションへ進み、record50の再生を確認。bank pending=0、queue=0、player/trial fault=0、待機期限の発動=0。タイトルの長い消音待ちはこの経路で解消した。Sound Testの1→2でも元のPS曲への切替とMAIN進行を確認した。No.2はこの媒体では非変換曲である。

一方、No.2→No.3ではnative曲のbankにも汎用ガードが掛かり、待ちを増やしていた。これを受けてstage7では上記のbank範囲限定とnative-only時の監視停止を追加。stage6の確認をstage7や全遷移の合格へ流用しない。戦闘性能の合格は未確認。

最終stage7（REDESIGN01_TRIAL01）で、通常DuckStation・8MiB・CPU100%のcold bootからオプションへ進み、Sound Test **1→2→3→1** と **13→14→13** を確認。13はrecord9専用処理の実ゲーム経路。各成功観測でbank pending・queue・player/trial fault・待機期限発動はいずれも0。元の曲No.2はcustom bound=0、それ以外は対応recordのbound=1を確認。復帰後の別時点でも演奏時計とMAINが進んだ。[版・状態hashと観測値](../manifests/redesign01-runtime-checks.json)。

13→1の最初の入力試行は選曲にならずNo.13を一時停止したため、成功例に数えない。その後キーを十分保持した13→14→13を確認した。Sound Test試験を戦闘性能・全遷移・音質合格に拡大しない。

## 再現手順

既存の非公開復元workspaceとF42 `short42-build` が必要。媒体・生成PCM・生成初期状態Cはrepoに含めない。

```sh
python tools/test_rebuild_async_bank.py --workspace /path/to/private-workspace --scope-bank
python tools/test_rebuild_async_rr0.py --workspace /path/to/private-workspace
python tools/build_rebuild_stage1.py \
  --workspace /path/to/private-workspace \
  --baseline /path/to/private-workspace/srwf-recovery/private/short42-build \
  --out /path/to/private-workspace/srwf-recovery/private/rebuild-new \
  --async-bank --compile-prepared --async-rr0 --fast-stop --bounded-queue --scope-bank
python tools/test_rebuild_source_batch.py \
  --workspace /path/to/private-workspace \
  --build /path/to/private-workspace/srwf-recovery/private/short42-build \
  --out /path/to/private-workspace/srwf-recovery/private/rebuild-test-new \
  --prepared /path/to/private-workspace/srwf-recovery/private/rebuild-new/src/prepared.c
```

新headerの構造体配置が全C翻訳単位で一致するよう、record9改変時は生成headerを明示的にincludeする。build reportにソースと生成headerのhashを保存する。MIPS未解決symbolなし・resident4MiB以内を確認する。媒体生成は既存 `assemble_f_diagnostic.py` を用いる。次の納品はCHDをAndroid対応ZIPにまとめ、Driveを介して行う。

状態の読取は `python tools/inspect_redesign01_state.py --state <private.sav> --core <FCORE.bound.BIN> --build <build.json>`。この納品版のcore/build hashを固定して検査する。

## 納品

[REDESIGN01_TRIAL01のDrive配置・hash](../manifests/redesign01-trial01-drive.json)。CHDとREADME、観測値、SHA256を標準分割ZIP（4ファイル）に格納。libarchiveで全volumeを読み戻し、CHDのSHA256一致を確認。Drive上の名前・サイズ・格納先も照合した。Android側の展開実機確認とゲーム受入は未実施。

## 配布ZIPの再取得検査（2026-10-31）

本人から解凍失敗の報告を受け、Drive上の4ファイルを実際に取得し直した。全4ファイルのSHA256が配布manifestのローカルhashと一致。7-Zip 25.01で4 volumeとして認識され、全4 entryの検査・展開が成功した。展開したCHDは326,113,198 bytes、SHA256 `ac7320aef09d9fc12c3b29a7e7a146b294eaa0ae0e0c13bd9d4083cb5677efa3` で元と一致した。従来のlibarchiveの順次読取りに加えて、ZIP目録からの展開も確認した。

Driveに保存された名前は正しい`.z01/.z02/.z03/.zip`だが、分割3ファイルもMIMEが`application/zip`であり、コネクタの取得用file_nameは`.z01.zip`等へ補正されていた。端末でも同じ補正が起きたかは未確認。これを原因と断定せず、アプリ名・エラー文・端末上の実ファイル名を照合する。MIME指定だけのmetadata更新では値が変わらなかった。配布4ファイルの実データは変更していない。

## PACK02への作り直し

本人の再作成指示を受け、旧ZIPと分割ファイルを入力に使わず、元CHDから7-Zip 25.01で通常ZIPを新規作成し、90MiB単位の`.zip.001`〜`.zip.004`へ分割した。新しい4ファイルは旧`.z01`等と混ぜない。`.zip.001`を入口として検査・実展開に成功し、CHD SHA256は元と一致。4ファイルを単純結合した通常ZIPについてPython zipfileの全entry CRC検査も成功した。ゲーム内容の変更はない。配布先と各分割hashは`manifests/redesign01-pack02-drive.json`へ記録する。

## REDESIGN01受領後の無音・切替異音（2026-10-31）

本人はPACK02を展開し、戦闘デモの動作は大きく改善して違和感がなくなったと報告。一方、Sound Testで数曲切り替えると全曲無音になり、1→2と3→4では切替中に強い音が出る（2→3では出ない）。No.4自体は最初に選ぶと再生できる。曲数追加よりこの残件を修正する。

添付ステートSHA256 `f340bafe1de090fef740ae64bf836b7ca81dbfcbf8bd7b40b7575a17ad13da91` はREDESIGN01の固定core/buildと5コード窓が一致。CD読込みとqueueは完了、playerはunbound、bank1がpending。24声のうちvoice0だけnative ENVX観測値32647が残る。shadow左右音量は0、ADSR2=0x5fde（Release shift30）、停止・ピッチ・自動更新フラグは0。現epoch98に対するOFF serial1769はON1328より新しい。customの最後の停止receiptはepoch89/session3で、現session4では書込み権限を持たない。

通常DuckStationで元ステートを再開し、MAINを781フレーム進めてもpending=2、completed=3のまま。診断用コピーでvoice0のshadow ADSR2のRelease部分だけを0にし、対応dirtyを立てると、同じ媒体・同じエミュレータの通常Flushと解放処理でpending=0、completed=4になった。コード、bank状態、SPU ENVX、allocatorは編集していない。これは解放阻害原因を絞る介入試験であり、配布版での修正合格や、既に拒否された選曲の自動再生とは区別する。[状態hashと比較値](../manifests/redesign01-mute-investigation.json)。

修正候補は、既存の同一epoch・消費済みOFF・8sample経過・停止状態の検査を通った閉鎖予定bankについて、**そのbankに属し左右音量0の残存声のみ**Releaseを速める。旧custom receiptがないnative割当ても対象にできるが、生きたlease、別bank、再発音、非zero音量は拒否する。次の観測で実SPU ENVX0を確認するまでbankは解放しない。

異音については、元のvolume rampがowner/bank一致の声のshadow音量を再計算する一方、customの余韻tokenが通常Flushによるage(+2)・ENVX観測(+6)の変化で失効する問題を確認。失効すると移植側の音量補正・fadeから外れる。

最初のstage9案はtokenを維持して毎フレーム余韻の演奏値を再計算したが、cold boot後のタイトル→オプションでMAIN進行が遅くなったため棄却。画面は黒く、record49のままで、後続の1→2等の入力試行を選曲成功とは数えない。この案のCHD/ZIPは未配布で削除済み。負荷増のある案をREDESIGN02として公開しない。

採用候補stage10では毎フレームの演奏処理をREDESIGN01のままにし、音量変更時だけ補正する。nativeのramp前に所有権が残る解放済みの声のshadow左右音量を保存し、native rampとcustom live更新の後、master音量の変化率を掛けて戻す。epoch/session/ポインタ/record（ageとENVXを除く）/再KONを照合し、再割当て後の声には書かない。LFOや音色の再計算・ADSR更新・bank解放は行わない。UBSan付きhost試験でnative gainの跳上がりを補正し、fade到達0と再割当て拒否を確認。聴感上の完全解消は別の受入項目。

再構築は上記stage7フラグに `--retire-release --fade-tails` を追加。host検査は `test_rebuild_async_bank.py --scope-bank --retire-release` と `test_rebuild_async_rr0.py`（それぞれ `--workspace` 指定）。非公開の `rebuild-stage10-core01` / `rebuild-stage10-media01` を新候補として作成。古いステートへ新コードを混入せずcold bootから確認する。

最終候補stage10はcold bootから **1→2→3→4→1→3→4→2** を確認。No.1=record49、No.3=record50、No.4=record57はbound=1、元PS曲No.2はbound=0で正常。各到達状態はqueue/pending/player fault/trial fault/待機期限発動が0。続いて同版の保存状態から **13→14→13→4** の実再生を確認した。ただし13→14はnative CD/load stage1の長い待ちがあり、全切替の高速化は未達。読込み中に次操作を入れた最初の追加試行は成功列に含めない。[固定版・状態hash・観測値](../manifests/redesign02-runtime-checks.json)。102.45秒の非公開PCM録音で再生継続を確認したが、異音の聴感合格とはしない。

REDESIGN02の状態読取は `tools/inspect_redesign02_state.py` を使用する。旧ステートには旧コードが含まれるため、旧版ステートを新CHDへロードする試験は新コードの検証にならない。本人の旧状態は原因調査用として保持する。

REDESIGN02試験版はCHDを通常ZIPの90MiB volume `.zip.001`〜`.zip.004`に格納する。展開入口は`.zip.001`。配布先・hashは[配布manifest](../manifests/redesign02-trial01-drive.json)。旧ステートを使わず、新しいCHDを起動し直す。
