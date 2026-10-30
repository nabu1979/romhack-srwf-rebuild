# F BGM移植の現在地

更新：2026-10-30。このページを現状の入口とする。固定チェックポイント内の記述・数値はその時点の証拠であり、現状の判定とは分ける。

## 目標と確認済み範囲

- 当面は**F全曲のSS版BGMへの置換**。音色・編曲・テンポ・ループと、元のボイス／SE／ゲーム進行を保つ。通常のDuckStation、8MiB RAM、CPU100%を前提とし、F完結編は後段。
- 共通経路の65登録に対するホスト比較・ネイティブ初期化モデルは検証済み。ただし、正式なPS/SS曲対応、全曲の実ゲーム再生・音質は未完了。既定のVAB判定は**51許可／14拒否のまま**。
- 代表曲と5系統の有限再生・参照比較を実施した。本人の試聴評価はその対象についての評価であり、全曲の受入へ拡張しない。

## DSP2：条件付き診断経路を実ゲームで比較

登録10の共有DSP2戻り成分に対して、固定のメモリレス処理・入力範囲・音量・制御順序・元音源の時刻誤差条件を検査する証明書とゲイン行列経路を作成。通常の51/14判定を緩めず、**診断版だけ**に接続した。

行列あり／dry対照を同じ楽曲・音源素材で生成し、両方とも登録10、fault0で有限再生・録音した。dryの停止操作後は録音出力が無音へ減衰し、通常の再生操作と次の登録8への切替も確認した。変更していない基準版へ戻し、登録14の進行を確認して終了済み。

**音質改善の確定ではない。** 同一の元音源full参照との100ms RMS包絡相関は、行列あり／dryで0–2秒が0.956／0.943、8–12秒が0.715／0.881、0–20秒が0.808／0.901。悪化側の数値もあり、独立録音の位相・発音時刻・包絡の違いを含む。試聴による受入、戦闘ボイス／SE共存、SPU側の声部解放、再生先頭へのリセット、実際のSPU発音タイミングの条件の成立は別途未確認。

## 高速LFO：時計方式は未採用、固定1760の有限経路を確認

時計scout v3/v4は高速更新の成立を確認できず未採用のまま。方式一般が不可能という証明ではない。別候補として、登録14の高速PLFOを持つ3つの音符を、選択位相・名目時刻・保守的release尾部を含む固定フレーズへ変換した。新たな既定許可は行わず、診断版に限定する。

1760候補は55/128の再標本化、18,949.21875Hz保存、SPU pitch1760。元95,088byteの音源bankを残した総量242,464byteで、共有SEやrelease尾部を削って収めていない。有限SoundSelect試験では、音楽bank・観測したSE bank・現在のreverb領域の非重複、Stop/Play後の再観測、録音、次登録への進行、基準版への復帰・終了を確認した。断片化履歴一般・戦闘ボイス／任意SE・全声部寿命の保証ではない。

同じ媒体の別のdebugger中断試験でA/B/Cそれぞれがnative program17/18/19、VAB1、key78へ到達し、適用pitch1760、SPU開始アドレス5CEC/7C3A/9014、通常のdirect KON書込みと次Flush後のアドレス進行・Sustainを観測した。**DuckStation内の有限発音経路の証拠**であり、実機・全gate/release時間・別の連続録音の声部分離を意味しない。breakpointを全解除し、変更していない基準版をcold bootして終了済み。

### 音の比較：機構の改善と音質受入は区別

全mix録音の平均スペクトルだけでは改善を分離できなかった。そこで、同じ選択位相・名目bend軌跡、gain／時刻合わせなしの孤立scalar比較を追加した。PLFOだけを735frame保持しbendは毎frame正確に与える対照に対し、200–7600Hzの時間周波数power類似度はA/B/Cで0.446/0.448/0.439から固定1760の0.941/0.942/0.957へ改善した。5つの事前指定callback位相例も同傾向だった。これは保持更新によるalias機構を避ける根拠であり、実際のcallback時刻を測った結果ではない。

一方、同帯域で対照より1.39/1.89/1.18dBの追加power低下があり、帯域制限・選択位相・ADPCM/Gaussian損失も残る。ADSR／gain／DSP／実際の演奏時刻を含む主観音質は未受入。全mixの小差を理由に候補を却下せず、有限経路と機構の証拠を保存し、必要な焦点比較を次段階とする。

## RR0：媒体05で有限寿命・native切替を確認、全65の受入とは分ける

通常FlushのKON消費、保守的warmup、所有権付きforce、KOFF/quietとbank保持、MAINからのcleanup・queued command保持を共有部品として実装した。media01のENVX snapshot guard、media02のSE再割当後quiet、media03のMAIN進行欠落はそれぞれ因果的な限定修正・回帰を記録した。media04は再Play成功後のnative切替が有限timeoutとなったが、原因を確定したとはしない。

media05では診断aggregateを追加し、登録9の初期RR0消費／自然解放、1回fade、generation2の同曲rePlay、旧bankのretire／unpin、custom teardownを経て、実際のNo17 Play後にnative状態0x81・queue/load-stage0を観測した。最終probeの旧gen2 dirty/tracked/force0、RRA pin0、errors0、MAIN ready/closed/unpinned各2。次の区間ではMAIN/tailが803進みcustom source更新は不変だった。初期pauseがguestを止めなかった時間窓は合格時刻として扱わず、generic_pending0/native_busy1への転記訂正も保存する。基準版cold boot・終了済み。

これは**有限のbank寿命とnative経路進行の合格**であり、media04原因の解明、No17のPCM／聴感、full song／全65、戦闘voice／任意SE、実機、WCETやproduction採用の合格ではない。証明書は登録9の2regionだけで、到達RR=0の追加登録は現censusでは0。51許可／14拒否は維持する。

今回の保存候補は、以前の未承認105件と、その後に封印した273件のsource／技術文書／hash・scalar証拠を**1つへ統合**する。現在作業中のcapability registry、bus4、正式mappingは含めず、旧105件の別保存を重ねて求めない。各歴史資料の「承認待ち」「準備済み」は当時の状態として残し、現在の判定は本ページとmerged checkpointの入口に分ける。

## 残作業

1. DSP2の音質・条件成立と高速LFO／RR0の共有処理を詰める。孤立モデル成功を実ゲームでの成立と混同しない。
2. 正式な曲対応を確定し、F全曲へ展開してボイス／SE・遷移・ループ・資源寿命を確認する。
3. 既存サウンドテスト53項目を同じBGM置換経路で聴けるようにする。条件付き承認の一覧外7件は、既存53件を保った低コスト追加案まで準備済みで、統合・実ゲーム確認はまだ。予定の曲作業を先に行う。

## 固定された証拠と復元入口

- [共通／ネイティブ再構成106](../private/astra_native_reconstruction_checkpoint106/files/srwf-recovery/private/native-reconstruction-closure-work/RECOVERY_AND_TEST_PLAN.md)
- [5系統・RR0・LFO葉・scout v2・サウンドテスト案](../private/astra_family_technical_checkpoint/README.md)
- [DSP2診断・時計scout v3/v4・容量監査](../private/astra_effect_clock_checkpoint/README.md)
- [固定1760・RR0媒体01–05有限寿命・復元source](../private/astra_fixed1760_rr0_checkpoint/README.md)

保存物は自作ソース、検査器、差分、入力／成果物のハッシュ、有限検証記録。原本・音声・生成媒体を含まない。復元してから別途承認された原本・ツールを配置し、本人環境で生成する。
