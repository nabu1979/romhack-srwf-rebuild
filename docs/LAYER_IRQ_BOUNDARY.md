# Layer clock integration: timer/IRQ coverage boundary

2026-10-28。新IRQ・production clock bindingは有効化しない。本書は既存accepted playerの入口を再利用するための静的証拠と、未解決のcommit境界を分離する。

## 今ある最も強い入口

`srwf_native_tick_tail.S`の`0x800fabb0` tail。native reentrancy lockを保持したまま元SEQ処理の後に入れ、元epilogueへ戻る。callbackを新設せず既存audio tickに従う。実行時間をboundedにし、既存critical wrapper、epoch/lease、foreign masks保護を維持する。

原作SLPS_017.27 SHA-256:
`8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`

`tools/verify_layer_irq_boundary.py`で原本hash、命令preimage、分岐先を再検証できる。結果は`manifests/layer-irq-boundary.json`。原本bytesは保存しない。

- `0x80053fa8`: `SsSetTickMode`呼出し、delay slotの引数1。
- mode jump tableのentry1 (`0x800525b0`)→`0x800fbcd0`。60を`0x801501f4`へ設定するNTSC経路。
- `0x80053fe4`: `SsStart2`。callback初期pointer `0x8012d544`は`0x800fa978`。
- `0x800fa9bc`: normal Flushがtailより前に実行される。
- busy/reentrant branch `0x800fa9ac`→`0x800fabb8`: tailを迂回。
- empty-slot branch `0x800fa9d0`→`0x800fabb0`: tailを通る。
- tailの元2命令はbusy lockをclear。56byte frameの元epilogueへ戻る。

これは登録可能な既存経路の静的確認であり、すべての成功callbackが実時間60Hzで来る証明ではない。現`stp` dispatcherも60Hz仮定を明記している。実呼出し間隔・skipped busy回・画面遷移中の停止は別途測定対象。

## source-step batchingを直接有効化できない理由

sourceの88sample/44100Hzを、仮にnative tail 60Hzへrational変換すると1tail当たり8または9 source eligible stepsになる。60tailで501stepと余り720/5280。

しかしtail時点でnormal Flushは既に終了している。8/9stepの間に同一noteのon/offが来ると、既存`sov_stop_locked`は安全上そのowned KONを消しKOFを立てるため、次Flushまで一度も実KONしない可能性がある。このowned-bit動作自体は正しい。source時刻精度と実発音成立は別問題である。

- 同一pending窓の短音を勝手に1native tickへ伸ばすとduration/音質が変わる。
- pendingを書き出すためextra global Flushを追加するとforeign SE/voiceのcommit順を変える。
- SsSetTickModeを高頻度へ変更すると元SEQ、SE、callback負荷等まで影響する。
- 新しいIRQを作るには、timer資源・優先順位・全caller・critical nesting・最悪実行時間の追加根拠が要る。

以上を無検証で採用しない。

## 実用的な段階的接続

1. 既存tailを唯一の入口として、未接続layer clockのtrace-only shadow実行を準備する。native callbackは呼ばず、期限イベント、同pending窓のon/off、必要仕事量を計測する。
2. 成功tail cadenceとbusy bypassを実測し、実測の時間供給方式とsource-step予算を決める。現在の明示snapshotを維持し、startup phaseを推測しない。
3. 最初のnative接続はcommit窓を跨ぐnotesだけを扱う試験に限定できるが、全曲成立とはしない。短音衝突が実曲でどれだけ発生するかを列挙してから、品質に影響する方針を判断する。
4. 元callback/Flush順、stop/close/pauseのunbind、generation/epoch保護、foreign masks不変を既存契約どおり試験する。

この調査で作成したものはcoverage verifierと指標のみ。layer_clock/native他担当ファイル、production、媒体、IRQ設定は変更していない。

## Registration path refined from original bytes

mode1/NTSC changes the internal mode to5. `SsStart2` calls `0x800fa668` with a0=0 (`0x800fa8c4`). Its mode5 branch sets byte `0x8012d54c` to1; the selected path calls registration wrapper `0x80102bbc` at `0x800fa7fc`.

An alternative path contains counter event `0xf2000002`, target `0x44e8`, and calls `0x8010f874`/`0x8010f73c` at `0x800fa814`/`0x800fa824`. **That path is not selected by the observed startup mode.** Its existence is not evidence of a spare timer or safe additional interrupt.

The registration wrapper itself dispatches indirectly through the table rooted at `0x8012eb64`. Direct callsites to the other registration wrapper `0x80102b5c` also exist in game and SDK code. Static JAL census cannot establish all runtime/overlay/indirect callback users.

### Narrow measurement gate before a dedicated music cadence

Capture, without installing a new interrupt:

1. Runtime `0x8012eb64` table targets, registration arguments/callers, and current timer0/1/2 count/mode/target plus I_STAT/I_MASK. Cover normal map/menu, battle with voice+SE, and load/transition.
2. CP0 SR at native tick entry, successful tail, allocator entry/exit; busy-bypass counts and timestamp gaps. Preserve original execution and avoid console/I/O in audio callbacks.
3. Time/cycle cost and maximum simultaneous pending work for existing callbacks. A nominal timer frequency alone does not establish budget or interrupt nesting safety.
4. For a proposed own-voice commit, trace dirty-shadow fields, ownership epoch, pending own KON/KOF and foreign bits before/after a normal Flush. Include voice stealing/stop/pause/close and repeat ADSR writes.

### Flush split is not simply a callable shortcut

Normal Flush performs per-voice auto-update/shadow writes plus shared KOF/KON/reverb/noise commit, then clears masks. Calling it faster globally affects foreign SE/voice. A hypothetical dedicated commit would need to consume only still-owned voice dirty state and own pending bits while preserving foreign state, then prove the next normal Flush does not repeat stale ADSR/KON or undo updates. Existing lease protection and own-bit release are necessary but do not prove this split. No high-rate own-flush implementation is enabled by this audit.

## Existing saved-state evidence

`tools/verify_saved_irq_snapshots.py` / `manifests/saved-irq-snapshots.json` read previously decoded title and Mazinger/Koji battle v004 RAM, without new media output. Both show:

- `0x8012eb64 -> 0x8012eb44`; registrar entry +0x14 is `0x801032b0`, generic IRQ registrar +8 is `0x80102f68`.
- Native sound callback `0x800fa978` is in slot4 at `0x8012eb94`; other seven dispatcher slots empty. Secondary callback is zero, mode byte1, nominal rate60, busy0.
- Native IRQ callback table begins `0x80103244, 0, 0x80105574, 0x80103358`; these two snapshots agree. Empty entries are not proof of a permanently free IRQ.
- Register pointer `0x8012eba8` is `0x1f801114` (timer1 mode address). Initializer writes0x100 through this pointer then registers dispatcher with IRQ argument0. This is original setup evidence, **not** permission to repurpose timer1.

Registrar `0x801032b0` writes callback table indexed by a0. Dispatcher `0x80103244` walks eight slots and calls nonzero entries at `0x80103284`. The saved dispatcher counters are1814/title and24003/battle; a single counter snapshot cannot measure frequency.

Serialized CPU/Timers/InterruptController fields were located but not decoded without a matching serialization source. I_STAT/I_MASK, actual timer count/mode/target and CP0 SR remain unreported, rather than guessed. Battle naming does not prove voice/SE were active at the exact saved instant. No new user capture is needed for the facts above; the remaining gate is a bounded trace from these states covering actual callback entry/tail gaps, original IRQ register values and foreign masks during voice/SE transitions. A static screenshot/save alone cannot replace that trace.
