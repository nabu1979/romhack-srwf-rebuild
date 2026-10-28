# 可変regionの輸送形式とVAB生成

確認日2026-10-28。全曲対応のためのホスト検証段階。現v007、Colab、既存SFSC v1再生経路は変更していない。

## regionとPCMの分離

同じPCMでもregionごとに鍵域・音程・pan・包絡が異なる。SFSC v2は16bit region IDを明示し、source programとsampleの一致をprofileで検証する。source programはnative VAB programではない。後者はsource program・channel・region laneから別途選ぶ。v1を暗黙解釈せず拒否する。

[Python codec](../tools/layer_score.py)と[C decoder](../driver/srwf_layer_stream.c)は全streamを検証後に公開する。切断、値域、未知opcode、非正規VLQ、region対応不一致を拒否し、同時刻のlayer順序を保持する。cursor復元だけではcontroller・演奏voice状態は復元されない。

[VAB staging](../tools/layer_vab.py)はregionごとの明示ADSRを要求し、実使用noteのnative program・channel・lane・region・sample対応を検査する。部分的なprogram表で片層を黙って落とさない。輸送形式のsample上限256とnative VAB上限255を別々に検証する。SPU空き容量・原作allocatorの保証ではない。

## 検証

- Python全試験132件成功、1件skip。新codec/VAB/plannerの24合成試験を含む。
- C decoderはGCC警告厳格化・ASan/UBSanで合格。Pythonとの全field比較は代表曲1997events、多層代表4373eventsで一致。
- [private入力回帰](../tools/verify_layer_transport.py)でrecord31は1712音・20910B、record26は3133 layer音・41250Bのv2往復が一致。
- record31のVAB stagingは旧VABと完全一致。旧変換器・runtimeを差し替えていない。
- [集計結果](../manifests/layer-transport-regression.json)。媒体・音源・scoreバイトは含めない。

## 未完了

この形式は初巡用で、初巡と定常巡のprogram差をruntimeへ接続していない。特殊loop、pitch上限、region別包絡/LFO、SE/voice共存、実発音数、両作品ABIと曲対応も別途検証が必要。音質のトレードオフと置換範囲はユーザー判断を求め、未確認要件を推測で埋めない。ホスト試験をゲーム再生成功と扱わない。
