# V3 clock scout runtime result — trial closed

2026-10-30. **No custom-workload latency qualification:** the scout remained
active during startup/loading but terminated between the last active loading
snapshot and the first bound custom-record snapshot. Exact transition timing
and causation are unknown. This does not establish that timer2 IRQ is
impossible during music, nor qualify an audio/production fast LFO or absolute
phase. The trial contained no SPU/pitch work.

- Private v3 media BIN SHA256
  `ed07e2ac3409ae44e6d17710e858d8ed7bac6e6c6ce1b93d70cb12a3bb829b11`;
  generated scout `aa3931e37ef6f3b3b31a622cf63f39ab7a8a690fa26f0b4abc063928bbdb18d4`;
  composed resident `68d537c14df4129350512a76211c756a076034f270e4c941394e5ab7d2763e75`.
- Cold boot 01:40:12 UTC; 8 MiB, CPU100% verified. At 01:41:17 scout active,
  fault0, services6484. At 01:43:14 it was active/fault0/services36435 but
  No17 custom record was not bound (record `FFFFFFFF`, bound0).
- At 01:44:25 record14 was bound and initialized, quality15, custom fault0;
  scout was already terminal. Terminal fault8 HALF_PERIOD_DELAY, services37474,
  active0, configured2, lost0, stops1, overflow0, early0; native-init no-op
  counted once. Services remained37474 after further ordinary progress.
- Max entry 36083 and scout endpoint 36120 timer /8 ticks; max interior319,
  post283 ticks. These are measured samples, not instruction-cycle WCET.
  High endpoint threshold is a rejection of this scout's latency criterion,
  not a claim of hardware ownership loss or an observed audio defect.
- `cleanup_pending=1`, `cleaned=0`: an inert own callback may have remained
  registered. Do not claim unregister occurred before closing the guest.
- The recorded entry and endpoint histogram sums both differ from services
  by48. Retained screenshot suggests entry bin1 `0xBC` rather than `0x8C` and
  possibly endpoint bin1 `0xDB` rather than `0xAB`, but the endpoint glyph is
  uncertain. No arithmetic-based correction; exact histograms are unverified.
- Scout closed without state save 01:47:00. Unchanged family baseline coldboot
  01:48:25 reached native title/options and No17 record14 quality15 init1
  bound1 fault0, with ticks `1a45`→`1a52` and source steps `10ee`→`115b`.
  It closed without state save 01:51:55; no DuckStation windows remained.

See `runtime-media-v3/GUI_STATUS.json` for operator-transcribed bounded owned
scalars and observation times. No raw RAM export, savestate or media upload was
made. Synthetic model review and media identity are documented separately in
`INDEPENDENT_REVIEW.md`, `test-report.json`, and `composition-report.json`.
