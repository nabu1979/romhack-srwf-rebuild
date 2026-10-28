# Source queue timing: bounded private probe

2026-10-28。原作のイベント発行時刻と実SCSP key-on書込みは別であることを、静的解析と開始1秒の限定probeで確認した。productionには接続していない。

## 静的根拠

`SDDRVS.TSK` SHA-256:
`59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8`

以下はファイルoffset。既存自作`ss_analysis_m68k_static.py`で命令と分岐を確認。

- `0x50e8–5154`: sequencer側の4byteイベント発行。base `0x8a00`、write index byte `0x8840`。IRQ禁止区間でindex更新とpayload書込みを行う。
- `0x16e0–170a`: timer handlerからschedulerへ進む。ここでSCSP KONを直接完了する構成ではない。
- `0x10c2–10d4`: foregroundがread index `0x8842`とwriteを比較し、空になるまでconsumer `0x2a56`を呼ぶ。その後にhost command等を処理する。
- `0x2a56–2ab2`: read index更新、slot読出し、event dispatch。note-onはtable経由で`0x311a`へ。
- `0x311a以降`: key regionの選択、layer展開、voice allocator。
- `0x3330–3454`: 通常PCM経路のvoice設定とSCSP key-on書込み。各layerの書込み後、slot0への最終commitもある。

**推論:** 実KONまでの遅延はforeground待ち、先行event、layer数、allocator経路等で変わる。一定の1ISR遅延として扱う根拠はない。

## 動的観測

既存承認済みssfplay core revision:
`a28e0d7e14a3dc04a486ea26f30bc52edad3dc4d`

coreと原作bytesは変更せず、既存objectsに自作`tools/ssf_queue_timing_harness.cpp`をlink。既存reference harnessのcapture出力選別へqueue RAM writesを追加した。既存APIはRAM/SCSP両方をcaptureするが、従来CSVはSCSPだけを保存していた。

既存private source referenceとplanを使い、44100Hzで開始後1秒を実行。解析はpreroll終了後に限定し、producerの4byte書込み完了とconsumer indexをslotで対応付ける。次consumerまでのKYONEX/KYONB書込み候補を結び付ける。

|項目|結果|
|---|---:|
|消費event数（初期controls等を含む）|82|
|note-on event数|2|
|全eventのqueue待ち|47–1128 samples|
|note1: queue待ち / consumer処理 / 合計|148 / 48 / 196 samples|
|note2: queue待ち / consumer処理 / 合計|188 / 17 / 205 samples|

合計は約4.44ms、4.65ms。captureのsample基準では固定88sample ISRの単純な1回分ではない。slot0 commitを独立noteとして重複計上しない。

## 再現

既存private probeの解析のみ:

```sh
python tools/verify_source_queue_timing.py
```

承認済みcore sourceと既存object群、private input/referenceがローカルに残っている場合だけ限定再実行:

```sh
python tools/verify_source_queue_timing.py --run
```

インストール・downloadはしない。core sourceの全blobを既存pinと照合し、既存objectsにhostだけlinkする。生成物は`private/queue_timing_probe/`に閉じる。GitHub保存対象は自作コード、本書、timing metricsのみの`manifests/source-queue-timing.json`。raw CSV、event payload、媒体、音声、RAM image、core sourceは含めない。

## 限界と統合への扱い

- isolated original-driver referenceであり、実機・ゲーム全体・全楽曲の最大遅延を測ったものではない。
- timestampはsample量子化される。同sample内の順序にはcapture行順を使う。
- candidateはSCSP書込みの観測であり、analog出音開始の測定ではない。
- 起動時controls backlogを含む。定常時に同じ遅延を付け足すべきとは結論しない。
- adapterはsource event順序を維持する一方、原作CPU負荷依存の遅延を固定補正しない。
- 原作allocatorの他voice再利用をそのままPS1へ移さない。既存leaseとforeign SE/voice保護は別の必須制約として維持する。
