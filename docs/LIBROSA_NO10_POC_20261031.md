# No.10「THE WINNER」librosa 比較 PoC

## 結論

librosa は**全曲の自動診断に取り入れる価値がある**。今回の 10 秒では、従来の全体平均から進み、差の大きい 0.5 秒区間と、音高に対応する周波数帯の候補を具体化できた。SS のエフェクト戻りを除いた対照も加えると、一部の CQT 差はエフェクト成分の違いと整合する一方、8–16 kHz の差は残った。ただし、混合音声から「どの楽器のどの発音が消えたか」や PS 側で KeyOn が実行されたかは判定できない。**全曲の異常候補を絞る検査として使い、声部単位の合否判定には使わない。**

対象は配布済み再構成版 `SRWF_F_SS_REBUILD22_TRIAL01` の Sound Test No.10、PS archive 5 → SS record 5。SS 側は再構成したホスト状態による孤立ドライバ参照で、SS 実機・実ゲームの録音ではない。PS 側は DuckStation での AAC 録音。Preview08 の同一ソースが復元できたという意味でもない。PS・SS とも独立した混合音のため、楽器、発音、エンベロープ、DSP、音量とタイミングの影響が重なる。

## 結果：差の大きい区間

既存の位置合わせを再実行し、SS 参照 0.00–10.00 秒に PS 録音 37.14–47.14 秒を対応させた。時間伸縮はしていない。表の時間は **SS 参照の開始から**で、PS 録音上の位置は各値に 37.14 秒を加える。

8–16 kHz の上位 6 区間を、全 10 秒に対する **一定の全体エネルギー比**で補正した構成差の小さい順に示す。補正は比較値にだけ適用し、音声波形や各区間の音量を変更していない。「生差」は元の音量を保持した PS/SS 比。AAC 列は同じ SS 音を AAC 化した対照/元 SS の構成差。

| SS 秒 | PS 録音秒 | 生差 dB | 全体比補正後 dB | SS AAC 対照 dB | SS 譜面上の同時レイヤー数（概算） |
|---|---:|---:|---:|---:|---:|
| 6.0–6.5 | 43.14–43.64 | -13.09 | **-10.43** | +0.03 | 16 |
| 5.5–6.0 | 42.64–43.14 | -9.10 | -6.44 | +0.09 | 22 |
| 5.0–5.5 | 42.14–42.64 | -8.76 | -6.10 | +0.41 | 14 |
| 2.5–3.0 | 39.64–40.14 | -8.71 | -6.05 | +0.16 | 10 |
| 7.5–8.0 | 44.64–45.14 | -8.15 | -5.50 | -0.04 | 23 |
| 7.0–7.5 | 44.14–44.64 | -8.10 | -5.44 | -0.18 | 18 |

最大候補 6.0–6.5 秒の構成差は、既存位置合わせを一定のまま ±60 ms ずらした感度確認でも -11.60〜-9.92 dB だった。これは局所的な時間補正を行った結果ではない。全 20 区間の生差、構成差、AAC 対照、エフェクト対照と譜面上の候補数は成果物 ZIP の `no10_windows.csv` にある。

譜面を名目テンポで時刻換算すると、6.0–6.5 秒には channel 9 / program 9 / sample 14、キー 74（D5）の予定音が約 5.985–6.522 秒にかかる。6.5–8.0 秒には同じ音色のキー 72（C5）や別 channel のキー 74 も重なる。この音色の SS 定義には effect bus 1、send level 7、direct level 6 がある。ただし時間は譜面からの近似であり、録音中の実際の SS slot や PS SPU の KeyOn ログではない。6.0–6.5 秒でも他に多数のレイヤーが重なるため、この音が欠けたという証拠にはならない。

## 音高・エフェクト・発音開始の切り分け

CQT の C5–B6 の構成差と SS エフェクト対照を下表に示す。CQT は音高ごとの周波数フィルターであり、C5 の列には他の音の倍音も入る。SS dry は SS 参照の DSP 戻り 16 本を孤立ハーネスでミュートした音で、各行はそれぞれの**10 秒全体**の CQT エネルギー比を使う。

| SS 秒 | PS − SS 構成差 dB | SS dry − SS 構成差 dB | PS − SS dry 構成差 dB |
|---|---:|---:|---:|
| 6.0–6.5 | -5.49 | -5.20 | -0.29 |
| 6.5–7.0 | -7.18 | -5.66 | -1.52 |
| 7.0–7.5 | -6.20 | -5.82 | -0.38 |
| 7.5–8.0 | -7.66 | -7.95 | +0.28 |

SS の dry 側にも同程度の差が現れ、これらの CQT 構成差の一部はエフェクト戻りの違いと整合する。一方 6.0–6.5 秒の 8–16 kHz は PS と SS dry でも -10.88 dB で、高周波差すべてをこの対照だけで説明できない。これは DSP を原因と断定する比較ではない。SS dry と PS にはそれぞれ異なるミキシング、位相、音源、エミュレーションと AAC の条件が残る。

6–8 秒で SS に十分なエネルギーがある CQT フィルターの中では、C6 中心 -8.80 dB、G5 中心 -8.74 dB、C5 中心 -8.44 dB が候補になった（いずれも全体比補正後）。C5 と C6 はオクターブ関係にあり、同じ音の倍音が両方に現れうる。特定の C6 や G5 の音符が欠けたとは判定できない。

librosa の onset 検出は SS・PS とも 48 件で、±60 ms の一対一対応は 47 件だった。SS 5.46 秒の検出と PS 8.77 秒の検出は対応しなかった。SS の AAC 対照は 48/48 件が対応した。SS 5.46 秒の ±0.1 秒には、譜面上で C5 を含む複数 channel の予定発音がある。ただし onset は混合音の立ち上がりで、同時発音の分離や音符単位の KeyOn 判定ではない。1 件の不一致を「音抜け」とは扱わない。

## 検出器の対照

元 SS の音声をメモリ内だけで加工し、事前に指定した帯域と 1 秒間を -12 dB にした。音声ファイルは書き出していない。

- 3.0–4.0 秒の 8–16 kHz 減衰：0.5 秒窓で -11.49 / -11.40 dB。閾値 -8 dB では該当 2 窓を検出し、残り 18 窓に誤検出なし。
- 6.0–7.0 秒の 2–4 kHz 減衰：CQT の C7–B7 で -11.18 / -10.61 dB。閾値 -5 dB では該当 2 窓を検出し、残り 18 窓に誤検出なし。
- 同じ 10 秒を別条件で AAC 化した対照は、上表の局所差より十分小さい。ただし PS 録音のエンコーダ設定と完全には一致しない。

この対照が保証するのは指定した帯域減衰の局所検出だけで、任意の欠落音符、別の曲、楽器やミキサーの識別能力は保証しない。

## 従来方式との差と次の検証

従来の同一音源・10 秒解析を再実行し、包絡相関 **0.9483**、クロマ類似度 **0.9091**、8–16 kHz 生差 **-10.73 dB**、全体 RMS 差約 **-2.66 dB**を再現した。この従来値は 10 秒全体の窓関数付き FFT で、0.5 秒 STFT の各窓や CQT の値と直接同一視しない。

今回新たに分かったのは、差が 6.0–6.5 秒で特に大きいこと、6–8 秒の C5–B6 成分の一部は SS のエフェクト戻りを消した対照にも現れること、および音声上の onset 不一致の候補時刻である。高音の聞こえ方を調べる範囲は従来より絞れた。**未判定**なのは、PS がイベントを発行したか、声が奪われたか、発音したが小さいか、音色・DSP のいずれが主因か、本人にとっての音質改善である。

全曲に展開する場合は、まず同一版の SS・PS 音源と位置合わせ、AAC 等の対照、曲ごとの静音領域とエフェクト条件を記録し、半秒窓の STFT・CQT と onset を候補抽出に使う。閾値は他曲・人工欠落・位相差・ダイナミクス差で校正する。候補には SS 実際の slot / KeyOn と PS の SPU KON・音量・pitch・voice ownership を同時刻で記録し、発音欠落と発音後の音色／音量差を分ける。現在の報告はその計測系の代替ではない。

## 再現

Python 3.12 の別環境に [requirements/librosa-poc.txt](../requirements/librosa-poc.txt) を導入する。今回の主要版は librosa 0.11.0、NumPy 2.5.4、SciPy 1.18.1、Numba 0.68.1、Matplotlib 3.10.8。実入力は `--workspace` 内の既存の `srwf-recovery/private` に置き、引数にはその親を指定する。SS dry 対照と `dry-harness.json` は [復元記録](CODEX_RECOVERY_20261031.md) の No.10 effect control から生成する。コードは入力・比較器・譜面・音色の SHA-256 を照合し、出力先の上書きを拒否する。

```bash
python -m pip install -r requirements/librosa-poc.txt
python tools/analyze_f_no10_audio.py --workspace /path/to/restored-workspace \
  --out /path/to/restored-workspace/srwf-recovery/private/no10-baseline-recheck.json
python tools/librosa_no10_poc.py --workspace /path/to/restored-workspace \
  --out /path/to/restored-workspace/srwf-recovery/private/librosa-no10-poc
PYTHONPATH=tools python -m unittest -v test_librosa_no10_poc
```

必要に応じて `NUMBA_CACHE_DIR`・`MPLCONFIGDIR` に書込み可能なディレクトリを指定する。STFT は 44.1 kHz / 2048 点 / 441 サンプル hop、ステレオ左右の power を加算。CQT は `soxr_hq` で 22.05 kHz に変換し C2–B8 の 84 半音、hop 220、左右の power を加算。波形の時間伸縮・局所ゲイン調整なし。onset 対応幅は ±60 ms。

SS dry が未生成の場合は、復元済み `family-pack-work/reference-audio/build_family_plan.py` に `no10-reference` と新規出力 `dry-plan.bin`、`--dry --probe` を渡し、検証済み `ssf_reference_harness` に同フォルダの `initial_batches.ssf`、この計画、`ss-record5-dry.wav`、`dry-harness.json`、秒数 `30` を順に渡す。ハーネス SHA-256 は `ffe99cecbddcbb59e2d1afb0328d7ee103bae0a7802cfc8cdebf0508bfcd54bd`、計画は `21e46f119c88dbd76447f595d995c95d7519f5e3155499b4e2270b6c24fb9a33`。この PoC は監視値 `mute_violation_observations=0` の metadata を検証する。

再実行では JSON、CSV、3 PNG の SHA-256 がすべて一致した。出力 JSON は `97eb59cd1f38b36e19a627ef11dffdc0fec23e0e0b50d66e407ed413dbbf8e6a`、CSV は `982855865cee6480db5dbc23eb0c6a4e869c78cd7ff1b55b98baf327377d1a7e`。グラフは `01_stft_spectrograms.png`、`02_cqt_difference_and_score.png`、`03_local_band_and_pitch.png`。図・統計の受け渡しは Google Drive を使い、元音源・生成 PCM・ゲーム媒体・セーブデータは含めない。

図と一覧を含む ZIP は [Google Drive](https://drive.google.com/file/d/1UReU5iVGnsB5UgiEwVVyQT6yueZPF8U7/view?usp=drivesdk) に配置した。[配布 manifest](../manifests/librosa-no10-poc-drive.json) にサイズとローカル SHA-256、Drive の読戻し範囲を記録している。
