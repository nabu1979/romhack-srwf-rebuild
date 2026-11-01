# SS/PS選曲表と曲名による対応確認（2026-11-01）

従来の短い音符列や混合音声の類似度とは独立に、両版の選曲表と曲名を照合した。PS元53項目中52項目で、対応するSS曲名の独自文字コード列が完全一致する。REDESIGN04で変換済みの元メニュー41項目は、すべてSSの選択番号とも一致した。追加No.54〜60は今回の照合範囲外。

[再現コード](../tools/inspect_f_soundtest_titles.py)と[結果](../manifests/soundtest-title-correspondence-20261101.json)。公開結果には原本の文字列バイト列を含めず、比較結果とSHA256のみを記録する。

## 根拠

SS実行ファイル`0`の0x060415ec〜0x06041620は、選択位置+88を曲名番号としてTSRのroot[23][36]を参照する。0x060416b8〜0x06041752は0x0604167cの59バイト表から選択値を取り、BGM要求0x060cac1eへ書く。TSR.BINは0x06013be4の展開処理に従って202,438バイトを完全消費し396,015バイトへ展開できた。各ポインタは**そのエントリ自身からの相対値**。

PS元53項目は0x8012ca74のcue/label対と0x80127164のcue→archive表を用いる。曲名描画は0x800e386cからresource[36][label]を参照する。PS曲名リソースは、hash固定したstage18 No.6ステートのRAMから読む。SSの曲名番号124〜128はPSメニューでは抜けており、No.37以降の単純な連番対応は誤りになる。

これは静的な選曲・タイトル対応の確認で、Saturn実機上の操作確認や音質合格ではない。タイトル比較が合うことを理由に、DSPや発音の問題まで解決したとは扱わない。

## 追加候補

| PS Sound Test | PS archive | SS record | 扱い |
|---|---|---|---|
| 5 | 0 | 0 | canonical変換済み素材を追加 |
| 6 | 1 | 1 | 同上 |
| 7 | 2 | 2 | 同上 |
| 30 | 24 | 24 | 同上 |
| 33 | 30 | 34 | 同上 |
| 35 | 27 | 27 | 同上 |
| 44 | 38 | 42 | 同上 |
| 45 | 39 | 43 | 同上 |
| 2 | 49 | 53 | canonicalでは拒否。既存bus4診断素材は別途確認可能 |
| 9 | 10 | 10 | live bus2未対応 |
| 50 | 50 | 54 | canonicalでは拒否。既存bus4診断素材は別途確認可能 |
| 12 | 3 | 3 | **曲名不一致**。番号だけで追加しない |

`menu50-eon`は先頭8件のみ追加し、既存42件の対応と効果音処理方針を引き継ぐ。追加に必要なのはルーティング表だけではなく、residentの楽譜・プロファイル・サンプル参照一式である。新しい50曲baselineからstage18相当の実行時修正を適用してstage19を生成した。REDESIGN04のcoreに表だけを後付けしていない。

## 再現

非公開作業領域の原本とステートを使う。入力のSHA256はコードと結果manifestに固定している。

```sh
python tools/inspect_f_soundtest_titles.py \
  --ss-exe "$PRIVATE/ss-recovered/inputs/ss-f/files/0" \
  --ss-tsr "$SS_UI/TSR.BIN" \
  --ps-exe "$PRIVATE/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27" \
  --ps-state "$STATES/redesign02-stage18-catalog-no6.private.sav" \
  --out /tmp/soundtest-title-correspondence.json
python tools/test_soundtest_titles.py
```

展開器のliteral・短距離/長距離の重複参照・拡張長・打切り・範囲外参照・出力上限・相対ポインタを人工データで検証した。6テスト成功。原本TSRの全消費、52タイトル一致、既存41対応との矛盾なしも別途確認した。

## 既存bus4素材を用いる52曲候補

`menu52-eon`はさらにNo.2→SS53、No.50→SS54を追加する。これらはcanonicalでは拒否されたままだが、既存のhash固定bus4診断reportには、他の10曲と同じ方針のEON/ドライ対が保存されていた。両曲のVH/VB hash、変更がtone mode byteの0↔4だけであることを既存検証器で再確認し、別の52曲baselineとstage20を生成した。source DSPとPSリバーブの等価性を示すものではない。

stage19（50曲）は新規起動してオプション到達まで確認。全曲走査を重複させず、追加2曲を含むstage20（52曲）で連続選曲を確認する。

No.9のbus2を同じEONへ流す変更はしていない。保存済み`family-pack-work/dsp2-solution/DESIGN.md`には、MIXS2→EFREG2が遅延ではなくメモリレス飽和器である解析と、入力範囲を制限した線形行列の実装がある。旧6曲診断版では比較実績があるが、現行52曲residentへの接続・現在の時計/寿命管理との検証は未実施。単なる「素材不足」ではなく、この接続が次の実装課題。

## stage20の有限実行結果

[全60項目の結果](../manifests/stage20-catalog-20261101.json)。52変換・8原版の全項目へ順番に到達し、bank pending/player fault/trial fault/MAIN未消化ticketは各観測点で0。新規10曲は各20秒、他は各4秒再生した。

発音要求18,587回、保護枠不足による通常allocatorへの1回限定fallbackは10回で、全て発音を回復し失敗は0。10回はNo.6（SS1）の観測区間で増えた。fallbackは音声枠不足時に既存音を奪う可能性があるため、全音の保持・音質合格とはしない。stage18の42曲走査でfallback0だった結果を新規曲へ一般化しない。

## No.9専用処理の現行接続

`menu53-matrix`/stage21はNo.9→SS10をさらに追加する別候補。専用行列の証明書、VH、sidecarを原本から再生成し、保存済みhashと一致した。原曲20秒も再生成し、旧検証のWAV SHA256 `b88f7723eee0f13bdf7600448650c63e67f428c777853e6f4cbf7302e06277c9` と完全一致した。

[接続コード](../tools/rebuild_checked_dsp2.py)は、hash固定の従来計算器が保存済み専用計算器の厳密なprefixであること、実際にリンクするprofile/first/steady/groupファイルが証明書と一致することを確認する。immutableな`record10_profile`を使う場合だけ専用行列へ渡し、他は従来計算器へ渡す。player/voice/stateの構造、音声数、割込み、グローバルリバーブを増やしたり変更したりしない。

[ホスト照合結果](../manifests/checked-dsp2-current-integration-20261101.json)。最初の演奏+5ループ、11,772発音（うち行列対象320）と6,036制御で、ALFO端点0/254を含む専用計算との一致と、別profileへの従来計算の一致をUBSan付きで確認した。原作側の時刻誤差・外部bus2入力なし等は元の条件付き証明の未証明前提として残り、これを実機等価性の証明にはしない。

```sh
python tools/test_rebuild_checked_dsp2.py --workspace "$WORKSPACE" \
  --build "$PRIVATE/rebuild-stage21-core01" \
  --out "$PRIVATE/stage21-matrix-host-test-new"
```

## No.12の転記訂正と対応の限界

stage21で原版No.12を再撮影し、画面は「νガンダム」と確認した。以前の「Ｚガンダム」は転記誤りで、元の転記manifestを訂正した。SS同じメニュー位置の題名は「メインテーマ」であり、独自文字コード列も異なる。

[原版No.12とSS3の比較](../manifests/no12-native-ss3-audio-20261101.json)では10秒区間の包絡相関0.9903に対しクロマ0.5827。包絡だけを根拠に同一曲とは認めない。同じ選曲位置という根拠と、同じ楽曲であるという根拠は別で、現段階ではNo.12のPS原版を保持している。

## No.12を同じ選曲枠として試す独立候補

stage21の53曲候補を保持したうえで、`menu54-version-pair`/stage22を別に作る。No.12はタイトルや旋律の同一性でなく、**両版の同じ選曲枠をSS側の曲へ置換する版差候補**としてPS3→SS3を明示する。原53枠の残り52タイトルと既存41ルートの一致が、このメニュー対応の根拠。νガンダムとメインテーマを同じ楽曲と認定するものではなく、54件目はこの区別をmanifestの`version_pair_not_composition_match`に保存する。

これにより元53項目すべてと追加No.54がSS対象になる。ただし追加No.55〜60のPS原版は保持。元メニューの置換範囲と、全F曲・全場面の完成や聴感受入は同じ意味ではない。

No.6のstage20保存点を追加読取りしたところ、論理保持7音はすべてnative側にも存在し、保持中forward音の欠落は0だった（[結果](../manifests/no6-stage20-gates-20261101.json)）。これは20秒時点の観測であり、それ以前に発生した10回のfallbackが無害だったという証明ではない。
