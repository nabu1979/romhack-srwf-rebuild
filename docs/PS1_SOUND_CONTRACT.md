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

F の RAM `0x800f9a38` は SEQ署名・版・tempoを読む `_SsInitSoundSeq`、`0x800f7918` は32slot管理を伴う `SsSeqOpen` と公開object署名で照合できた。ゲームBGM側 `0x80054adc` が後者を呼び、引数a0は `0x801a0008`、a1はcontrol blockの `+0x14e`、返却slotを `+0x14c` に保持する。F完結編の同形呼出は `0x80057390 → 0x800fc73c`、SEQバッファも `0x801a0008`。

F の別のゲーム側呼出 `0x80055d20` は同じslot管理関数へ配列上のSEQポインタを渡す。SE側共有と推定するが、symbolや実行traceでは未確認。共用音声ライブラリ全体を置換するのでなく、BGM経路だけを分離する設計上の根拠。

F の `0x800f7748` 付近に24voice×8halfwordをSPUへ書く初期化処理がある。独自BGM開始時にこの全体初期化を流用すると他音声を壊すおそれがある。

### 元 VAB / voice allocator を利用する境界

公開データ [PsyQ 430 LIBSND signatures](https://github.com/lab313ru/psx_psyq_signatures/blob/master/430/LIBSND.LIB.json)（Git blob `da4dfcbed6adaa385ba7a17f4a8deabe18148a7f`）と [LIBSPU signatures](https://github.com/lab313ru/psx_psyq_signatures/blob/master/430/LIBSPU.LIB.json)（`f965f66c2ef9a2ea124e3019de72b4bd1164c3bc`）を自作の読取り専用matcherで照合。relocation部分以外の**object全体**を比較し、両作それぞれLIBSND98・LIBSPU29 objectが一意一致した。署名を実行したりSDKを導入したりはしていない。これは下表のsymbol識別を支持するが、作品全体のSDK版が必ず4.3であることやruntime安全性の証明ではない。署名データ・原本byte列はprivateのみ。

| symbol | F RAM | F完結編 RAM |
|---|---|---|
| SsSeqOpen | `0x800f7918` | `0x800fc73c` |
| SsSeqPlay | `0x800f9ea8` | `0x800feccc` |
| SsSeqStop | `0x800fb898` | `0x801006bc` |
| SsSeqClose | `0x800f72b4` | `0x800fc0d8` |
| SsSeqSetVol | `0x800fbe08` | `0x80100c2c` |
| SsVabOpenHead | `0x80101b38` | `0x8010695c` |
| SsVabTransBodyPartly | `0x801022f8` | `0x8010711c` |
| SsVabTransCompleted | `0x80102578` | `0x8010739c` |
| SsVabClose | `0x80101738` | `0x8010655c` |
| SpuMalloc | `0x80101bd8` | `0x801069fc` |
| SpuFree | `0x801017b8` | `0x801065dc` |
| _SsVmKeyOn | `0x800fea48` | `0x8010386c` |
| _SsVmKeyOff | `0x800fefa4` | `0x80103dc8` |
| _SsVmSeqKeyOff | `0x80100ee0` | `0x80105d04` |
| _SsVmAlloc | `0x800ff238` | `0x8010405c` |
| _SsVmFlush | `0x800fdcc8` | `0x80102aec` |
| SsUtAllKeyOff | `0x800fc1c8` | `0x80100fec` |
| SpuGetVoiceEnvelope | `0x800fe638` | `0x8010345c` |

**F固有のload/play/stop境界（命令列で確認）**：control blockは `0x80145820`。`+0x149` はcommand ringの残数、`+0x14a` はload状態（2なら再生開始側へ進む）、`+0x14b` はplay状態、`+0x14c` はSEQ ID、`+0x14e` はVAB ID、`+0x144/+0x146` は左右音量。

- load側 `0x80054690` は `SsVabOpenHead(VH,-1)` を呼び、返却VAB IDを保持。内部から `SpuMalloc` を使うため、音源アドレスの固定予約を仮定しない経路がある。
- `0x8005470c/0x800548c8/0x800549ac` は `SsVabTransBodyPartly(source,bytes,vab_id)`。転送量を128-byte境界に分割し、端数を持ち越す。元ゲームの転送waitを省略しない。
- 再生側 `0x80054ac4` は `SsVabTransCompleted(0)` を待つ。`SsSeqOpen` の後、音量設定・`SsSeqPlay` へ進む。
- **この間の `0x80054afc` は `SsUtAllKeyOff`**。実体はmask除外voice以外を広く初期化/停止する。BGM経路だから安全とみなして全体を流用してはならない。
- 停止側 `0x80054dc8 → 0x80054dd4 → 0x80054de0 → 0x80054dfc` は `SsSeqSetVol(id,0,0) → SsSeqStop → SsSeqClose → SsVabClose`。SEQ/VAB IDをそれぞれ-1へ戻す。`SsVabClose` は `SpuFree` に到達する。元の順序とキャンセルの所有IDを保持すること。

**note APIの観測契約**：`_SsNoteOn` (`0x800f9838`) の呼出準備とcalleeを照合。

- `_SsVmKeyOn(packed_seq_sep, vab_id, program, key, velocity, pan)`。O32の第5/6引数はcall時SP+16/+20。戻値は割り当てvoiceのbitmask、失敗には-1がある。program内toneのkey範囲/priorityを調べて `_SsVmAlloc` を利用する。
- `_SsVmKeyOff(packed_seq_sep, vab_id, program, key)` はvoice管理表の同じ所有ID・VAB・program・keyに一致するものだけを停止する。
- `_SsVmSeqKeyOff(packed_seq_sep)` は同じ所有IDに属するvoiceだけを対象とする。別SEQを無条件に停止しない。
- `packed_seq_sep` は低8bitがSEQ slot、高8bitがSEP index。MIDI channelそのものではない。通常SEQはSEP=0。有効slotの初期化状態・channel volume/current channel等を `_SsVmKeyOn` が参照するため、任意数値だけ渡すことは不可。
- `_SsVmAlloc` は空きvoiceだけでなくpriority・envelope等を比較して既存voiceを選び得る。**元allocatorを使えばSEを絶対に奪わない、とは言えない。** 試験曲VABのpriority設計と同時SEの実測が必要。
- `SsSeqCalledTbyT` (`0x800fa978`) は再入防止状態を使い、冒頭で `_SsVmFlush` を呼ぶ。自作schedulerを元tickのどの段階で動かすか、更新の競合・1tick遅延を含めて確定する必要がある。

### カスタムscheduler用のSEQ contextと停止契約（静的確認）

F の `SsSetTableSize(0x80145df0,5,1)` 呼出は `0x80053f98`。使用可能なのは5 SEQ slots、各1 SEP。contextは `*(0x801501f8 + slot*4) + sep*0xb0`。`SsSetTableSize` 内 `0x800fbafc` および `SsSeqClose` 内 `0x800f71c0` が context+0x98 のflagsを0にする。`SsSeqOpen` 自体のflagsクリアは確認していない。**正常初期化またはClose後にOpenし、返却slot・VAB ID・flags==0を確認し、SsSeqPlayを呼ばず独自schedulerへ渡す**経路が最小候補。既存SEQを再生しながら自作schedulerを重ねない。

`SsSeqStop` はslot allocationを保持するが、`_SsSndStop` (`0x800fb718`) が即座に所有SEQのKeyOffを要求し、flagsにbit4を残す。次の `SsSeqCalledTbyT` はbit4を見て**再びStopを実行してからflagsを0にする** (`0x800fab60/0x800fab74`)。したがってStop直後にカスタムnoteを開始すると次tickで消える。停止完了flagsを確認しないStop→即発音は禁止。Stopはcurrent channel、program/pan/channel volume等も初期値へ戻す。Closeはslot bitmapも解放するので、Close後の古い所有IDは利用不可。

発音に必要なBGM自身のcontextは current MIDI channel byte `+0x17`、VAB byte `+0x26`、pan bytes `+0x27[channel]`、program bytes `+0x37[channel]`、channel volume halfwords `+0x60+2*channel`。`_SsNoteOn(slot,sep,key,velocity)` がこれらを読み、上記 `_SsVmKeyOn/Off` を呼ぶ。KeyOnはcurrent channelを参照してvelocityを補正し、voiceにもchannelを記録する。独自呼出でchannelを無視してはいけない。contextの更新と発音は元tickと競合しない区間で行う必要がある。

KeyOffの照合はowner/VAB/program/keyまででMIDI channelを区別しない。同program・同keyを複数channelで重ねた場合の停止を個別音符として扱えない。pitch bendもowner/VAB/program照合のvoice群に作用するため、同programを共有するchannelの独立bendは未保証。試験scoreの重複・bend使用を確認し、必要ならprogramを分離する。KeyOnのlayer途中で割当が失敗し戻値-1となる場合もあり、返却maskだけで完全rollbackできるとは限らない。中断は所有SEQ全体のKeyOffを基準とする。

### tick・転送・RAM寿命

F は `0x80053fa8` で `SsSetTickMode(1)`、`0x80053fe4` で `SsStart2`。mode1のNTSC側は60Hz値を `0x801501f4` に設定する。callback pointer `0x8012d544` の初期値は `SsSeqCalledTbyT`。timer callbackの登録経路があるため、ゲームBGM処理1回を常に1audio tickと扱わない。元tickはreentrancy lock `0x801501ec` と冒頭Flushを持つ。独自schedulerをFlush前後どちらに置くか、APIのpending writeと1tick遅延を実行確認する必要がある。

`SsVabTransCompleted(0)` は非blocking pollで、元BGMは0ならOpenを行わず待つ (`0x80054acc–0x80054ad0`)。元転送完了判定を残す。VAB CloseはSpuFreeを呼ぶが、これだけでhardware envelope退役完了を保証しない。停止・pending voice flush・RAM解放の実測は未完了。

**0x801a0000はエントリ全体の常駐を保証しない。** 元load `0x80054634–0x80054648` はVB開始offset（entry第2word+4）までのSEQ+VH領域だけをread要求し、VBは別chunk経路でSPUへ転送する。原本Fで観測したSEQ+VH読込み量の最大は42,860 bytes（entry18）、entry0は21,040 bytes。これも予約上限そのものを証明しない。ディスク上の全エントリサイズをRAM空き容量として用いてはいけない。code/scoreを同バッファに置くならVB前へ明示配置し、read長と実RAM上限を別途検証する。code/data/ADPCM全部が元241KBエントリ以内、という比較だけでは不十分。

隣接RAMの実利用も確認した。EXE table `0x80127154` の4wordは `0x801ac000, 0x801b4000, 0x801b8000, 0x801bc000`。別音声bankのload経路 `0x80055258–0x80055294` は control+0x15a をindexとしてこのtableを読み、選んだaddressをread先に渡す。したがって `0x801a0000` から48KiB以上伸ばすと最初の別bank bufferへ衝突する。**48KiBは観測した隣接境界であって、全寿命を通じた正式な空き領域保証ではない。** EXE全体の近傍LUIと直接pointer走査だけでは、別overlay・間接pointer・DMAによる同領域使用を排除できない。

試験scoreは `tools/compact_trial_score.py` のSFSC v1へ圧縮済みで、17,486 bytes・1,997 events。全音楽fieldと同tick内順序をPython roundtripおよび自作C decoderで照合した。展開済みnoteのduration/absolute timingに含まれる元duration-extension/reference/rest構文は再生streamへ重複実行しない。loop開始/終了tickとtempoは保持するが、runtime loop carryは未実装。実際の(sourceprogram,channel)組合せは26で、channel別program分離のVHサイズは `32+2048+26*512+512=15,904B`。score+VHだけで33,390B、48KiB境界まで15,762B残る。ただしdummySEQ・header・alignment・実装code・状態領域・pending note管理等を全て含めた実サイズと寿命で再判定する。decoder単体MIPS-I textは2,460B。圧縮成功を実ゲームの安全性保証として扱わない。

次曲load前にも `0x800545bc–0x800545fc` でBGM音量0→Stop→Close→VabCloseがある。独自generationをこの処理とバッファ再利用**より前**に無効化し、tick側から旧code/scoreに到達できないことが必要。元BGMバッファの全利用者・上限・割込み中の再利用は未確認であり、現時点で同領域実行hookは有効化していない。

**次の設計候補（未実装）**：SS由来sample/toneをVABとして元loaderに割り当てさせ、正規に確保したBGMのSEQ所有contextの下で、**自作schedulerがSS由来イベント・tempo・loopを処理し**元voice APIへ発音要求を渡す。既存SEQへ単に差し替える方式ではない。固定SPU RAM/voice maskを安全と仮定せず、元mixing管理を共有するための境界候補。ネイティブMMIO adapterは比較実験用として残す。

ゲームpatchへ進む前に、有効なSEQ context確保、bankの完全転送、tick同期、同音重複note-off、voice steal/priority、SE・voice共存、pause/resume、停止/退役/VAB解放順序を確認する。関数識別のみで媒体patchを有効化しない。

### VAB toneとvoice shadowの候補境界（まだgame adapter未実装）

`_SsVmKeyOn` は選択toneのcenter/shiftを読み、`note2pitch → SsPitchFromNote` (`0x800ff734`) を使う。`tools/ps1_analysis_pitch.py` は原本のsemitone/fine lookupをprivateに読み、非負fine shiftの命令式を再現して試験21regionのcenter/shift候補を探索する。試験曲の既存量子化pitch targetとの差は最大約1.885 cents。これは静的近似の比較で、音質保証ではない。

ADSR1/2はKeyOn呼出中 `0x800ff61c/0x800ff634` にtone+0x10/+0x12からvoice shadowへ同期コピーされる。ただしADSR2のrelease rate下位5bitにはglobal `0x80151228` が加算され、31にclampされる。toneを一時更新してKeyOn後復元する案はaudio critical sectionと自bankの限定が必要で、元bit列が無加工で送られるとはいえない。

別案として元KeyOnでowner/allocator/sampleを確保後、**返却maskが単一voiceで現在も自owner/VAB/program/keyであることを確認してから**、同critical sectionでshadowへ明示値を設定する境界がある。Fのvoice shadowは `0x80150fc0+16*voice`、L/R volume +0/+2、pitch +4、sample start +6、ADSR1/2 +8/+10。dirty byteは `0x80150fa0+voice`、volume=0x01、pitch=0x04、ADSRは元KeyOn同様0x30を既存bitsにORする。Flush自体は0x10の検査でADSR1/2を両方転送し、0x20独立branchはない。sample/KON/KOF等の既存dirtyを消さない。KeyOnNowはpitchをvoice管理 `0x80150a94+54*voice` にも保存するため、基準pitchとの整合を無視しない。

Flushの `0x800fdf4c–0x800fe040` はshadowをSpuSetVoiceAttrへ渡すが、その直前にvoice管理 `0x80150aae+54*voice` / `0x80150aba+54*voice` が非zeroならauto-update callbacksを実行する。新割当時には `_SsVmAlloc` の `0x800ff49c/0x800ff4a8` が両fieldを0にする。それでも後の元controller、SsSeqSetVol、fade/pauseがshadowを再計算する可能性は残る。独自発音で一度overrideすれば以後不変、とは扱わない。元BGM音量操作との接続・退役時の所有確認・IRQ競合を含めruntime確認が必要。

## 試作コアの境界

`driver/srwf_bgm_core.*` は自作のhost試験用scheduler/所有voice管理コア。ハードウェア書込みはcallbackへ隔離し、coreは予約されたvoice以外をcallbackへ渡さない。bank範囲・順序・tempo・loop先を開始前に検査し、世代不一致の操作は拒否。停止時は自分が鳴らしたvoiceのみ解放する。

`driver/srwf_spu_backend.*` は既アップロードbankを前提としたregister-write adapter。bounded note tableから明示的SPU pitch/ADSR/左右音量を取り、voice固有registerと単一bitのKON/KOFのみを出力する。fake-MMIOでvoice範囲・address/8・上下KEY register・誤ったnote/sampleの拒否を検査。グローバルreset/mastervolume/reverb/noise/IRQ/DMAを変更しない。

**所有maskと音源RAM範囲は実ゲームで未確認で、実MMIO sink・媒体パッチはまだない。** テスト値を実機予約値として使わない。SPU音色変換、ADSR、pitch/volume/pan、元allocatorとの契約、SE/voice共存、IRQ/DMA、画面遷移、CPU負荷、RAM寿命、ループ音声は別途実測が必要。KOFはrelease開始であり、即時退役ではない。停止後も音源RAM/voice予約はhardware退役まで維持する。SPUレジスタ仕様の参照と制限は [driver/README](../driver/README.md) に記載。
