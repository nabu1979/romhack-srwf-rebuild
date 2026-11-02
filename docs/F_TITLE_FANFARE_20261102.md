# MUSIC57_TRIAL01：タイトル直前のファンファーレ

[Drive配布フォルダー](https://drive.google.com/drive/folders/1TWY7hr6HX8RY_xyGedg0FBvxlHjWutoL)。MUSIC56_TRIAL02を基準に、旧No.60（PS archive68、要求78）をSS版の音声へ差し替える。サウンドテストは57項目になり、新No.57の曲名欄は068。旧No.56〜58の未変換データは引き続き表示しない。旧No.57/58のグレンダイザー／ライディーンと、新No.57のファンファーレを混同しない。

通常DuckStation、8MiB RAM、CPU100%。4分割ZIPの全ファイルを同じ場所へ保存し、`.zip.001`から展開する。旧版のエミュレータステートは使わず通常起動する。

## SS側の音源を特定

本人は「No.55の後」「タイトル表示前」「短い効果音・ファンファーレに近い」と確認した。通常のBGM譜面とは別の、**ADPCM.XAにある音声ID 0x7f00**だった。

- 展開TSRの`0x8eb2`にopcode22、引数FE・01。handler `0x06018d68`は`FE×128+(01−1)=0x7f00`をPCM要求へ渡す。
- 音声索引は展開TSR `0x14363`。group254/item0は、ADPCM.XA内の相対sector142379、長さ1023単位。hostは長さを128倍し、130944 sampleを終了閾値にする。
- ADPCM.XAの開始LBA101750から、絶対LBA244129へ到達する。ファイル末尾37 sectorを抽出・固定hash照合。18900Hz、mono、XA ADPCM。後ろのpaddingを含むデコード長149184 sampleのうち、原作hostの閾値までを使う。

SS原版をYabause libretroのHLE BIOSで通常起動し、SH2からサウンドドライバへの要求を採取した。無入力・新規backup RAMの有限試験。frame225に起動曲48を開始、frame1266にPCM開始命令85、frame1678にタイトル曲49を開始、frame1684にPCM停止86。BGM49は先にロードされているが、ファンファーレ中には演奏開始していない。タイトル前の音をBGM49に誤対応させない。

同じ実行のPCM書込みを復元し、特定したXAをFFmpegでデコードした先頭130944 sampleと照合した。相関0.9999899、差分SNR42.25dB。原作デコーダとFFmpegの丸め等の差がありbyte一致ではない。関連SH2コード3区間は原本EXEと一致。[実行証拠](../manifests/title-fanfare-source-runtime-20261102.json)。SS実機の音質受入ではない。

前段の[静的棚卸し](../manifests/startup-source-inventory-20261102.json)ではSE.BINの256 record／609 sequenceを調べた。音符数やgate長だけでは同定できず、PCM経路の実行記録で解決した。BGM49要求の正しいTSR位置は`0x8e6b`で、`0x8e69`は画像資産の引数。

## 移植方法

SSの圧縮音声をデコードし、ゲイン1.0で18900→22050Hzへ変換、SPU ADPCMの単発sampleへ符号化。原作のPS archive68の同じ領域に1声のSEQ/VABとして格納する。BGM譜面番号を捏造したり、ゲーム中にPCMをソフトウェアデコード／CDストリーミングしたりする方式ではない。

発音はkey60・center72でSPU pitch2048、reverbなし。素材に録音済みの響きを含むため追加reverbは掛けない。sample末尾のENDはrepeatなし。SEQは7.5秒でnote-off、12秒で終了し、元archive68の終了時刻を保つ。実データ87312 byte、元の音源予約領域104512 byte以内、archive全体112224 byteは不変。ゲイン変更・クリップなし。符号化段階のSNR37.36dBはSPU補間やゲーム内の最終音量を含まない。[変換記録](../manifests/title-fanfare-asset-20261102.json)。

既存56曲のcustom演奏コード・素材、戦闘スキップ・画面修正は維持する。resident内の選択表4 byteと、そのCRC契約を更新する。BGM.BINの配置・索引は変えず、archive68だけ差し替える。

この追加曲は原版のSEQ/VAB再生機能を使う。したがって「全ての曲をSS素材にしたら原版ドライバを丸ごと削除できる」という状態にはならない。効果音・ボイスとの共用部分もある。今回の軽量化効果は測定していない。

## 確認範囲

通常起動からタイトル直前の新sample発音と、続くSSタイトル曲49への切替を確認。新sample発音中は1声、pitch2048、指定ADSR、residentコード範囲・native hookが新媒体と一致。原音の聴感・Androidでの確認は本人評価を待つ。サウンドテストNo.57の発音→自然終了→停止→再再生→No.56（SS61）への復帰も確認。7状態で演奏・bank・読込みのfault/待ち0、新sampleのSPU RAM内byte一致、code範囲とhookの一致。[実行記録](../manifests/music57-runtime-20261102.json)。CHD内部検証・展開raw一致・分割ZIPの展開CHD一致を確認。[配布識別情報](../manifests/music57-trial01-drive.json)。

後続の本人指示により、使用箇所が確認できない旧No.56（archive55／要求66）は対象外とした。旧No.57/58も本人確認により本編未使用。使用確認済みの対応対象の追加移植は一区切りとし、[固定構成での演奏処理整理](F_AUDIO_SLIMMING_20261102.md)へ進む。未使用データまで同定・変換したという意味ではない。

## 再現

原本、RAM、PCM、ステート、媒体は非公開領域を使う。PythonはNumPy/SciPy、音声抽出はFFmpeg、SPU符号化はrepoの自作codec。

```sh
python tools/prepare_f_title_fanfare.py --ss-raw "$SS_RAW" \
  --tsr-unpacked "$TSR_UNPACKED" --ps-bgm "$PS_BGM" \
  --out "$FRESH_PRIVATE/title-asset"
python tools/assemble_f_title_fanfare.py --workspace "$RESTORED" \
  --baseline "$MUSIC56_TRIAL02_MEDIA" \
  --music-build "$RESTORED/srwf-recovery/private/rebuild-stage24-core01/build.json" \
  --asset "$FRESH_PRIVATE/title-asset" --out "$FRESH_PRIVATE/media"
```

基準raw SHA256 `a0afce3412a6d69f07d91cc50e514f47398d208291fc4090a1a4173b5cd3ed6e`。MUSIC56_TRIAL02のDrive ZIPからCHDを展開し、chdmanでrawへ戻せる。基準のbuild.json/FCORE.bound.BINも必要。生成媒体は通常DuckStationで確認する。

SSソース同定の再現は、解析専用エミュレータを別途使う。これはPS側の通常DuckStation条件を置き換えない。

```sh
git clone https://github.com/libretro/yabause.git "$PRIVATE/yabause"
git -C "$PRIVATE/yabause" checkout 8926b0c6c347f8c5c755911ddb0ac695420ffbf8
python tools/prepare_f_ss_boot_probe.py --source "$PRIVATE/yabause"
make -C "$PRIVATE/yabause/yabause/src/libretro" -j4
cc -O2 -I "$PRIVATE/yabause/yabause/src/libretro/libretro-common/include" \
  tools/ss_boot_trace_host.c -ldl -o "$PRIVATE/ss_boot_trace_host"
mkdir "$PRIVATE/boot-trace"
SRWF_PCM_LOG="$PRIVATE/boot-trace/pcm-writes.bin" \
  "$PRIVATE/ss_boot_trace_host" \
  "$PRIVATE/yabause/yabause/src/libretro/yabause_libretro.so" \
  "$SS_CUE" "$PRIVATE/boot-trace" 1710 \
  >"$PRIVATE/boot-trace/trace.log" 2>"$PRIVATE/boot-trace/core.log"
python tools/analyze_f_title_source.py --capture "$PRIVATE/boot-trace" \
  --ss-exe "$SS_EXE" --decoded-wav "$FRESH_PRIVATE/title-asset/source.wav" \
  --out "$PRIVATE/source-evidence.json"
```

frame固定のPCM採取窓はこの新規backup RAM起動専用。別のタイミングを同じ記録として扱わず、必要なら採取窓と根拠を更新する。再生成した記録の入力hashは再生成物自身で計算する。
