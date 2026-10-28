# PS1 F: dry曲と戦闘ボイス／SE共存の限定試験

確認日2026-10-28。**媒体・原作命令モデルを検証済み、実戦闘の聴感／共存は未確認。**

ユーザーSlack1793174299.054269の戦闘前state（マジンガーZ、兜甲児）を診断。ヘッダv004、serial SRWFMODEXE、8MiB、全21hook一致。画像で甲児Lv5・ロケットパンチ攻撃確認を確認。現在の論理cue14→archive entry14、queue0/state0x81、SEQ全bytes一致、VHは原作が書き換えるprogram reserved欄だけ異なる。custom tickは解除済み・fault0で、タイトル試験曲から通常曲へ復帰した状態も確認できる。ただしこの一時点だけでは戦闘開始後の再選曲や共存を証明しない。

## v005の変更範囲

- 原本BGMのentry14（276500B）だけをv004のdry曲record119476Bへ置換。他79entryは原本一致で、タイトルcue49/entry45も原曲に戻る。
- EXE内の重複索引終了wordは`0x80110040`、3951716→3794692へ更新。archive索引とruntime索引を同時に検証。
- VBはv004終端修正済み、VHは既存dry、core全bytesはv004一致。残響A/B、priority、SE／声処理の変更なし。
- 独自playerは曲番号ではなく厳密な試験SEQ markerで識別。原作の選曲／ロード／停止／音量／close経路を維持し、通常曲は元APIへ戻す。

実抽出媒体のstrict loader13ケース通過、原loader/Partly命令モデルはVAB103536Bを転送してstate2完了、load hazardなし。他79recordとcore等の一致は`tools/verify_psf_battle_trial.py`、[識別・媒体metadata](../manifests/battle-trial-evidence.json)。CD copy/polls/SPU DMAは明示stubであり、音声の同時再生やCD競合の実測ではない。

## ユーザー実試験

1. `SRW_F_MIO_BATTLE_v005.chd`を8MiB設定でcold boot。**旧stateをロードしない**。RAM内EXE/index/hookが旧版へ戻るため。通常メモリーカードsaveのロード、または序盤の同じ戦闘まで進行する。
2. タイトル曲は原曲。マジンガーZ／甲児／ロケットパンチの攻撃へ進め、ミオ曲・甲児の声・攻撃SEが同時に鳴るか確認する。
3. 異音、欠落、曲の中断／テンポ乱れ、進行停止を確認。戦闘中に別曲へ変わる場合は、切り替わった時点を記録する。
4. 戦闘終了後の通常曲復帰、次の戦闘、通常操作を確認する。

v004は保全。これが通っても全曲移植やF完結編の受入にはしない。実ボイス／SE共存は今回の最優先の未検証項目。
