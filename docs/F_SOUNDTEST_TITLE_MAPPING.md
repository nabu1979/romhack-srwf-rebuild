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
