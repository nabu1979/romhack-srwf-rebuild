# PS1 F: original reverb coexistence and fx2 trial feasibility

確認日: 2026-10-28。**静的監査と原作命令モデル検査。実ゲームの残響A/Bは未実施・後回し。**
原本識別・RAM/raw offset規則は [PS1_SOUND_CONTRACT](PS1_SOUND_CONTRACT.md)、
SS側の実測は [SCSP_DSP_AUDIT](SCSP_DSP_AUDIT.md) を参照。

## 結論

元voice allocatorとそのreverb shadowを使えば、**voiceを複製せずに、送る／送らないの
二値選択を行う経路はある**。ただし、SSのIMXL2/5/6をそれぞれ独立したsend量のまま
再現すること、fx2を同一音響処理として移植することは、この経路だけでは成立しない。
原作SEと同じglobal reverbを使うため「BGMだけの設定変更」と扱うのも誤り。
現時点では、限定的なnative近似を比較する候補であって採用決定ではない。

## 原本PSFで確認した事実

対象EXE SHA256:
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`。
以下はRAMアドレス。raw offset = RAM - `0x80010000` + `0x800`。
再現用 `tools/ps1_analysis_effect_contract.py` は原本hashを確認し、table値と
領域hashだけをprivate reportへ出力する。

|箇所|確認した動作|含意|
|---|---|---|
|`0x80053fb0`–`0x80053fe0`|type4、depth左右0、feedback0、delay0、work clear(type4)、reverb on|初期type4は事実。ただし再生中depth0とは限らない|
|`0x8012d4cc + 4*4`|type4 base=`0xf204` (8-byte単位)|work領域候補は`0x79020..0x7ffff`、`0x6fe0`=28640B|
|`0x80054ff4`–`0x80055014`|control base`0x80145820`の+13/+12から左右depthを設定|ゲーム側の後続commandでdepthが変わる|
|`0x800541e0`–`0x80054208`|reverb off、type0、depth/feedback/delay0|終了・再初期化経路を無視した固定設定は残らない|
|`0x800fec98`–`0x800feca4`|選択VAB toneのbyte1をtemporary mode`0x8015129a`へコピー|tone modeを利用する元経路がある|
|`0x80100304`–`0x80100378`|mode & `0x04`により、そのvoice bitをreverb shadowへset/clear|値4、bit2。音量段階ではない|
|`0x800fe0b0`–`0x800fe0cc`|shadow`0x80150a84/86`を24-bit maskに組み立て、SpuSetReverbVoice(mode8)|Flushごとに全maskを書換えるため、直接EONを書くだけでは不整合|

`SpuSetReverbModeParam` (`0x800fce98`) はpreset baseをmalloc管理領域と照合
(`0x800f7018`) して衝突を拒否する経路を持つ。**これは全局面でwork RAMが予約済み、
空いている、または拡張可能という証明ではない。** type4の領域を勝手に広げない。
元SEQのcontroller経路にもtype/depth/delay/feedback変更callがあるため、通常BGM復帰で
何を復元するかは現在値・元shadow・実行順の観測が必要。

現staging VABはmode0でreverb無効。この監査では変更していない。

## ハードウェア制約

SPUにはvoiceごとの二値EONと、全voiceで共有する一つのreverb回路がある。
入力左右量・出力左右量・反射／comb／all-pass係数とdelay addressはglobal設定。
処理は22.05kHz、出入りはfilterを介し、workは指定baseから512KiB RAM末尾まで。
EONは通常出力も残す。master enableの解除だけでは既存tailの出力は止まらない。
アドレスは8-byte単位であり、native fx2の44.1kHz処理と同一ではない。
[PSX-SPX SPU reverb仕様](https://psx-spx.consoledev.net/soundprocessingunitspu/#spu-reverb-registers)

## fx2との具体的な差と候補

SS referenceで829 notesがMIXS1へ送られる: IMXL6=567、5=253、2=9。
基準6に対するsend倍率は1、1/2、1/16。directのpanとは独立したmono入力で、
現在の原作host設定ではeffect return0/1も中央へ戻す。
このため「EONを全部on、global depthを調整」では同時発音中の三段階send比を保てない。
voice音量で補正するとdirectまで変わる。チャンネルごとの送信強度をnative global入力
係数で代用することもできない。voice複製や高速EON変調は今回の候補に含めない。

fx2の主なtap約300ms/225ms、filtered feedback、入力直通成分に対し、nativeの
reflection/comb設定を使う**近似候補**は考えられる。まず既存type4 work範囲を
上限に一つのprofileを検討し、tap・feedback・帯域・direct+returnの音量を測る。
ただしpresetを似た名称で選ぶだけでは成立しない。必要な履歴容量・各addressの
読み書き順・wrap衝突を検証するまで係数やwork配置を確定しない。

代表曲全体の近似試験を行うなら、二値sendへの縮約方針と失われる差を先に明示する。
完全再現のように黙って置換しない。既存SEが同じ回路へ送られている場合、profile変更で
SEの響きも変わる。SEを勝手にdryへ変更するのも保存要件を満たさない。

## 実ゲーム試験へ進む条件

1. 元loaderで確保した試験VABとwork RAMの非重複を、SE bank／voice再生を含め確認。
   8MiB CPU RAMがあってもSPUの512KiB制約は消えない。
2. allocatorから返されたvoiceとgeneration/ownerを確認し、そのvoiceのmode/shadow
   のみ更新。foreign EON bitsを保存し、次のFlushにも反映されることを確認。
3. profile・depthの変更は元commandと競合しない境界で行う。通常曲復帰、停止、再開、
   マップ遷移の復元値とtail退役を検証。再生中のshared work clearは禁止。
4. 元SE／音声のreverb使用を実測。共有profileの変更を許容できないなら、この近似は
   不採用または保留とし、SEを犠牲にして進めない。
5. dry統合で音程、EG、同時発音、SE/voice共存が成立した後、同一条件でnative近似を
   A/B確認。元SS referenceとの相違を記録し、CPU/RAM/声数の実測を伴わせる。

**次の最小実験**: BGM音源を元allocatorへ統合した段階で、変更前のtype4 profileを
維持したまま、単一所有voiceのmode0/0x04切替を観測する。EON shadow、SE foreign bits、
work範囲、音声停止・復帰を確認する。これはfx2再現試験ではなく、native経路の安全性
確認。通過後に初めてprofile近似を評価する。現時点で実装・媒体生成は行わない。

## 原作命令モデルの限定結果と優先順位

2026-10-28: `tools/verify_psf_reverb_contract.py`／[結果](../manifests/reverb-contract.json)。原版KeyOnのmode04/00は選択voiceのEONのみset/clearし、2種類のforeign sentinel maskを保持した。FlushはEONをMMIOへ反映し、profile/depth/work/masterを書き換えない。原版Stop→FlushはKOFを発行するがEONは残し、native tailを即切断しない。未変更の原作SE bank0/program0/owner0x21が同voiceを再利用すると自身のdry EONへ戻り、foreign bitsを保持した。MMIOは明示模擬bank、CD/SPU transferはstubなので実際のSE／戦闘ボイスとの同時再生の証明ではない。

`trial_reverb_ab.py`はsource send非zeroに対応する35toneのmode byteだけ04にする候補生成器。3段階sendを二値へ縮約する近似で、PCM/VB、global profile/depth/workを変更しない。5つのguard／局所変更テストを追加した。ただしユーザー（Slack1793173806.804269）が戦闘で声／SEとの共存確認を優先したため、残響媒体は**圧縮途中で停止・未公開**。v004 dryを基準とし、次の試用版にはこの変更を含めない。

次は実際の戦闘cueを戦闘前stateから識別する。resident driverはID49固定ではなく厳密SEQ markerで判定するため、特定できた戦闘entryへ同じdry曲を限定配置する。現builderのentry45限定とEXE内重複索引は対象実測後に一緒に見直す。置換record119476Bに対し既存80entry中54は格納可能だが、対象未同定のため選択しない。

診断stateは新媒体の実行開始に流用しない（RAM内EXE/index/hookを旧版に戻すため）。受入はcold boot→ゲーム内通常saveロード、または序盤を進行し同じ機体・武器で実施する。BGMと実ボイス／SEの同時再生、戦闘終了時の通常曲復帰、連続戦闘を確認する。必要入力は戦闘直前stateと機体・武器、通常ロードする場合はメモリーカードsave。現時点ではタイトルstateしか保有していない。
