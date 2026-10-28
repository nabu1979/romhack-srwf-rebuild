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

## First/steady profile boundary

`layer_loop_profile.unify` merges native program identities by
`(source_program, channel, lane)`, not traversal-local numeric IDs. It checks the
shared region/sample tables, definition conflicts, note coverage and union
capacity, then remaps copied notes without changing source program, duration,
controls or layer order. The private 65-record regression passes, with a maximum
of 37 shared native programs. The previously observed 470 changed source-note
mappings across records 19/22/37/42/55/58 are retained.

This is not a two-pass player. In particular, the first-pass `canonical()` tempo
construction must not be reused directly for steady traversal: source tempo loop
position is separate from note loop position. Controller, bend, tempo and active
voice continuation remain runtime work. No duration truncation or state reset is
introduced here.

The isolated C decoder also compiles with the existing Zig 0.16.0 toolchain for
MIPS1, soft-float, freestanding. Decoder `.text` is 2112 B, `.rodata` 40 B,
data/bss zero; its only undefined symbols are memcpy/memset, supplied by the
existing freestanding helper. An isolated size-probe link has text 2240 B,
data 8 B and no undefined symbols. This is compile/link evidence, not PS1
execution or game integration.

After the shared-profile fixture, the host suite passes 139 tests (1 skipped).
The additional seven tests include traversal-local ID collision, bank mismatch,
missing coverage, wrong identity, duplicates, no-loop behavior and union overflow.

## Runtime connection preparation

See [source-tick continuation](LAYER_CONTINUATION.md),
[independent source tempo state](SOURCE_TEMPO_STATE.md), and
[source bend-word state](SOURCE_BEND_STATE.md). These isolate loop membership,
absolute gate deadlines, tempo Q8 phase and converted channel bend state without
changing the accepted production player. Source static evidence and bounded
host fixtures are distinguished from actual original-game execution.
