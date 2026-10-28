# 全曲展開への適合性調査

確認日：2026-10-28。最新READMEの「両作品へ展開できる見通し」を具体化する段階。全曲移植完了や正式受入ではない。v006/v007の反復比較では本人が差を認識できなかった（Slack1793190895.284179）ため、この一点の追加調整・再試聴は行わない。

## 初期走査と現在の補正

初期走査の曖昧region/program/CC判定は、[原作driver意味解析・多層実変換](SS_LAYER_CONVERSION.md)で補正した。以下は旧走査値を含む。現在は原作program保持・全一致region展開を検証し、多層代表のprivate PCM変換まで実施。媒体とColabは未変更。

## 初期走査

原本SS F BGM全65レコードを読取り専用で走査し、現行の前進loop再標本化・単発自然終了と同じ寸法規則を適用した。[コード](../tools/audit_ss_catalog_readiness.py)／[メタデータ結果](../manifests/catalog-readiness.json)。この初期走査ではPCM変換・媒体変更・音源配布は行っていない。原本SHAでrevisionを固定。曲名はordinalから付けない。

- 全65件のsequence構造を既存parserで認識。ただし制御命令の意味や全曲再生の成功ではない。
- 20レコードで現行の「一音に一region」解決が成立しない。内訳は重複region 2,453音、program範囲外489音、key領域なし8音。重複を勝手に一つへ絞らず、原作のlayer選択／重ね発音規則を確認する必要がある。
- 旧走査でrecord1/2/6/17/30/52の非zero bank／CCを未対応としたが、原作解析でCC32は全0、CC0/5/6/98/99は診断のみと確認。勝手な無視ではなく原作dispatchを根拠に分類する。
- record7に現方式のSPU pitch範囲外。丸め・clampによる音程変更はしない。
- record8は使用音色に現loop計画で扱えない境界がある。record61のpingpongは多層解決後に60 layer発音で実使用と判明。旧一意region走査では曖昧音符が除外されていた。
- 現方式で計画に成功した宣言sampleのADPCM合計は7,328〜111,232B。record8/61は未対応sampleを除く不完全な合計として区別する。ただしSE/voice/reverb予約・VAB管理情報・配置を含まないため「全曲がSPUに安全に収まる」根拠にはしない。
- note gate重複は最大30（record1）、record46は28、record62は27。release/sustain/loop carryを除く下限であり、完全なvoice需要ではない。原作の発音優先・終了条件と合わせて扱う。
- 64/65件がミオ専用12program/21sample/125key-fitの固定寸法と異なる。寸法一致する1件でも互換性・同定の証明ではない。

## PS側への対応

PS Fは80組のstart/end、F完結編は80境界値＝79区間。旧比較ツールは後者専用だったため、[比較コード](../tools/ps1_analysis_compare.py)を`--layout paired|boundaries`必須へ修正し、合成5試験を通した。実入力の再解析ではFの非空60区間、完結編の非空76区間を解析。未校正の「共有8音断片10以上・次点2倍以上」閾値でSS一意候補はF40件／完結編42件。閾値は同定精度の保証ではなく、候補すべて`identity_verified=false`。音程断片による候補は曲名・logical cueの確定ではなく、曖昧な候補を保持する。

## 次の実装ゲート（優先順）

1. **実施済み**：PS両レイアウトの比較を明示・検証し、表誤読を排除した。候補の曲名・logical cue同定は未完了。
2. 重複region・program/bank・CC5/6/98/99とprogram loop carryの原作規則を確認済み。特殊loopと残るcontroller/voice carryを検証する。
3. ミオ専用固定テーブルを、検証済みsong profileに応じた寸法・資源上限を持つ構造へ移す。未対応曲は失敗理由を返し、黙って脱落させない。
4. 複数曲切替とF完結編固有ABIを別々に検証。単一スコア・marker31・F固有hookを番号だけで全曲化しない。

配布・再現はコードのみのColab方式を維持する。追加のゲーム媒体や音源をrepo/配布コードへ含めない。既存v006と代表試験成果は保持する。
