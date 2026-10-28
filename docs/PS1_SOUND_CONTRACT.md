# PS1 F / F完結編の音声境界：静的確認と未確認事項

確認日：2026-10-28。対象は非公開原本から抽出した実行ファイルと BGM アーカイブ。以下は静的解析であり、パッチ適用・ゲーム内再生成功ではない。

## 入力とガード

| 対象 | 実行ファイル SHA-256 | BGM SHA-256 |
|---|---|---|
| F / SLPS_017.27 | `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d` | `300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb` |
| F完結編 / SLPS_019.24 | `94eda13d943f476e7c547571579f3f52b5b6df6177ad0f38621b54f4e03782fc` | `e052a1a0b93233246f36c387af52ea8d7820942123337ec1f4fcceeb6126361f` |

両 EXE のロード基点は RAM `0x80010000`、PS-X EXE ヘッダは `0x800` bytes。従って以下の RAM アドレスに対応するファイル位置は `RAM - 0x80010000 + 0x800`。アドレスだけでは他版へ適用しない。

| 候補経路の原本照合領域 | raw offset / length | 原本領域 SHA-256 |
|---|---|---|
| F RAM `[0x80054a64,0x80054b24)` | `0x45264` / 192 | `3e0f2c19ea6f86f00037bb6f25b1f7ec9a5af22e5a7657260a9aea35d464c878` |
| F完結編 RAM `[0x80057318,0x800573d8)` | `0x47b18` / 192 | `ec0bcd6371bf6d12da122d8bb11ccfc006d15101e046b9c8cd983de99ff0c125` |

これは調査範囲を固定するガード候補であり、書換え承認箇所や安全なフック範囲の確定ではない。原本命令列・ゲームデータは repo に複製しない。

## アーカイブ

`tools/ps1_analysis_archive.py` で確認：F は80件の開始/終了ペア、F完結編は80境界＝79区間。各32-bit LEポインタは**自身の格納位置からの相対値**。F は60曲、F完結編は76曲が非空。

各非空エントリでは、SEQ は先頭+8、VH は `entry + u32(entry)`、VB は `entry + 4 + u32(entry+4)`。全曲で SEQ/VAB 署名、VH サイズ `32+128*16+programs*16*32+256*2`、VAB全長、サンプルサイズ表合計×8と実VB長が一致。最大VB長は両作258,864 bytes。**これは空きSPU RAMや予約領域を証明しない。**

`tools/ps1_analysis_seq.py` で全非空SEQをENDまで構造解析。これは音色・ループ・ポリフォニーの再現検証ではない。`tools/ps1_analysis_compare.py` の8音断片類似度は候補抽出専用で、曲名識別や同一編曲の証明に使わない。

## 実行経路

F の RAM `0x800f9a38` は SEQ署名・版・tempoを読む初期化候補。`0x800f7918` は32slot管理を伴う呼出元。BGM側候補 `0x80054adc` が後者を呼び、引数a0は `0x801a0008`、a1はcontrol blockの `+0x14e`、返却slotを `+0x14c` に保持する。F完結編の同形呼出は `0x80057390 → 0x800fc73c`、SEQバッファも `0x801a0008`。

F の別のゲーム側呼出 `0x80055d20` は同じslot管理関数へ配列上のSEQポインタを渡す。SE側共有と推定するが、symbolや実行traceでは未確認。共用音声ライブラリ全体を置換するのでなく、BGM経路だけを分離する設計上の根拠。

F の `0x800f7748` 付近に24voice×8halfwordをSPUへ書く初期化処理がある。独自BGM開始時にこの全体初期化を流用すると他音声を壊すおそれがある。

## 試作コアの境界

`driver/srwf_bgm_core.*` は自作のhost試験用scheduler/所有voice管理コア。ハードウェア書込みはcallbackへ隔離し、coreは予約されたvoice以外をcallbackへ渡さない。bank範囲・順序・tempo・loop先を開始前に検査し、世代不一致の操作は拒否。停止時は自分が鳴らしたvoiceのみ解放する。

`driver/srwf_spu_backend.*` は既アップロードbankを前提としたregister-write adapter。bounded note tableから明示的SPU pitch/ADSR/左右音量を取り、voice固有registerと単一bitのKON/KOFのみを出力する。fake-MMIOでvoice範囲・address/8・上下KEY register・誤ったnote/sampleの拒否を検査。グローバルreset/mastervolume/reverb/noise/IRQ/DMAを変更しない。

**所有maskと音源RAM範囲は実ゲームで未確認で、実MMIO sink・媒体パッチはまだない。** テスト値を実機予約値として使わない。SPU音色変換、ADSR、pitch/volume/pan、元allocatorとの契約、SE/voice共存、IRQ/DMA、画面遷移、CPU負荷、RAM寿命、ループ音声は別途実測が必要。KOFはrelease開始であり、即時退役ではない。停止後も音源RAM/voice予約はhardware退役まで維持する。SPUレジスタ仕様の参照と制限は [driver/README](../driver/README.md) に記載。
