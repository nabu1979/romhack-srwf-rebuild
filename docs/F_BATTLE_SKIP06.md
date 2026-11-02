# BATTLE_SKIP06_TRIAL01：スキップ後の武器画面破損を修正

2026-11-02。[Drive配布フォルダー](https://drive.google.com/drive/folders/1Uvtv6qRqOduaJZyywDTxnUfQsZUD2hyV)。本人は05で従来の不具合が解消しているように見えると報告し、武器選択画面に斜めの模様が重なる状態を提供した。**原因はスキップ結果表示のGPU packetと文字表示の共有領域。06では結果表示のpacketを専用領域へ分離する。** BGM素材54曲、演奏待機処理、顔対策、R1プロローグ早送りを維持する。

`.zip.001`〜`.004`を同じフォルダーに保存し、ZArchiver等で`.001`から展開する。通常DuckStation、RAM 8MiB、CPU100%。**旧ステートは旧コードと破損した描画データも復元するため、新CHDを通常起動し、ゲーム内のメモリーカードセーブから再開する。** [配布・hash](../manifests/battle-skip06-trial01-drive.json)／[入力・実行記録](../manifests/battle-skip06-runtime-20261102.json)。

## 原因と切り分け

本人のversion82ステートはSHA256 `0a11bbc93faa99f87100faf206f60657be5e1d45e0fc866d569a5d12eb2fc4a8`。05の全resident code範囲・宣言hookと一致。スキップ受付3回、計算・確定4回、表示phase7/fault0、BGM/bank fault0だった。

原MAP renderer `8005b6c0`は、header `801468f0`の+20/+24が指す二つの領域へ40byteのPOLY_FT4を生成する。元の領域は`801906e8`と`8018fce8`、各64個分。後者は文字用16byte SPRT_8の領域と重なる。スキップ実装はactor・metadata・paletteを退避していたが、このGPU packetの所有を分離していなかった。

本人の状態には、`8018fce8`から80byte間隔で8個、長さ9word・opcode `2c`のpolygon headerが残る。片方の描画リストにそのうち7個が入り、もう片方には入らない。文字処理が更新した座標・リンク等がpolygonの頂点として解釈され、大きな不正描画になる。片面だけに残るため、入力・タイミングによって正常表示と崩れた表示が切り替わる。

同じ本人ステートの私有コピーで、この8個の**header 16byteだけ**を長さ3word・opcode `75`へ戻す対照を作った。BGMコード・texture・palette・文字座標は変えず、再開直後と上下選択で正常表示になった。この対照は原因確認用であり、配布版の修正ではない。

さらに、破損前の固定戦闘確認状態から同じ□操作を実行した。05は当該文字headerの5個をpolygonへ書き換え、戦闘後のユニット情報画面でも模様の重なりを再現。06は同じ文字headerを保持し、武器性能一覧の表示・上下選択・開き直しが正常だった。両版ともスキップ受付・計算・確定は各1回。

最初の「GPUのVSync呼出し中にBGMを処理しない」候補は不採用。開き直しだけでは改善して見えたが、上下選択では崩れ、追加BGM処理を全て外しても再現した。これは表示面のタイミングを変えた比較で、原因除去ではなかった。06の`f_main_yield.c`は05と同じ。

## 実装

- `--display-packets`で専用5120byte（64×40byte×2面）をresident BSSに確保する。原headerのcapacityとpointerを確認できない場合は、スキップ表示を開始しない。
- 元pointer二つを既存のglobal leaseへ追加。結果表示中だけ専用bufferを参照し、最後の描画が終わる`DrawSync(0)`後に元pointerを復元する。元文字packetへの書込み・一律header修復・ゲーム素材の差替えはしない。
- 追加BSSはMAP script/metadataの後ろへ置き、code/data・asset・BSSの重なりをbuilderで拒否する。元2MiBのheap/stackは広げない。
- native hook58、wrapper3812/4096byte、core3739648byte。accepted BGM core内は従来と同じ3 callsiteの接続だけ。曲の再変換はない。新optionなしのbuildは05のimageとbyte一致する。

## 確認と限界

|確認|結果|
|---|---|
|本人の破損状態のheader対照|変更16byte。再開・Down・Upで正常表示。画像や音声の差替えなし|
|同じ戦闘前状態→□|旧05は文字header5個を破損。06は保持、計算・確定各1回、表示phase7/fault0|
|06の結果表示後→武器性能一覧|開く・Down・Up・開き直す4点で正常。共有領域のpolygonが両描画リストとも0、BGM fault0|
|通常戦闘→マップ復帰|最大callback間隔5 VSync≒0.083秒。600 VSyncで譜面10.00127秒、1200で20.00054秒。既存の改善を維持|
|通常起動|配布CHDの通常起動→メモリーカードのコンティニュー→マップ復帰。code/hook一致、record38 bound1、BGM/bank fault0、pending0|
|静的・host検査|既存5本のC/UBSan、Python契約3件、05 imageの一致再生成|
|配布媒体|CHD内部検証、再展開rawのSHA256一致、4分割ZIPの展開CHD一致。Drive metadataは名前・サイズ・親folderを照合|

保存VRAMだけを画面表示の合否には使わず、実際のSoftware rendererの画面も確認した。画面・ステート・媒体は非公開、公開記録はhash・状態値・命令形式に限る。VSyncによる譜面の数値は音声全成分の一致判定ではない。今回の武器一覧の連続操作は固定状態での有限確認であり、全戦闘・長時間・Androidの保証ではない。本人の新CHDでの確認はこれから。

## 再生成・追跡

原本・識別済み私有入力と既存toolchainが必要。05以前を再生成する際は新optionを付けない。

```sh
python tools/build_f_skip_input_probe.py --workspace "$RESTORED_WORKSPACE" \
  --state "$STATES/stage22-skip-player-moved-prompt.private.sav" \
  --out "$FRESH_PRIVATE/core" --display --display-packets --portrait-reuse \
  --song-clock --main-yield --fastmem --prologue --base 0x80584000
python tools/assemble_f_skip_candidate.py --workspace "$RESTORED_WORKSPACE" \
  --skip "$FRESH_PRIVATE/core" --out "$FRESH_PRIVATE/media" --write-media

# private control only: not a migrated game save or a distribution patch
python tools/inspect_f_weapon_packets.py --state "$USER_WEAPON_STATE" \
  --package "$BATTLE_SKIP05_PACKAGE" --music-build "$STAGE22_CORE/build.json" \
  --header-control "$FRESH_PRIVATE/header-control.sav"

# Authenticate the candidate's post-skip state and inspect both GPU lists.
python tools/inspect_f_weapon_packets.py --state "$POST_SKIP_STATE" \
  --package "$FRESH_PRIVATE/media" --music-build "$STAGE22_CORE/build.json"
```

buildの`input.sav`を通常DuckStationで再開し、□を0.2秒押下、15秒後に保存。元のMAP上で○→ユニット情報→武器性能を開き、上下・開き直しを確認する。診断状態の実行はcold boot確認と区別する。BGMの比較は既存`prepare_f_battle_clock.py`→`probe_f_transition_ticks.py`→`analyze_f_transition_ticks.py --record 14`で同じ通常戦闘を使う。[残作業](F_REMAINING_20261102.md)。
