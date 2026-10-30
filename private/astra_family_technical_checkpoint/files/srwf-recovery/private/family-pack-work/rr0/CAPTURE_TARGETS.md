# Finite internal family captures

Nominal seconds from musical Play, calculated from authenticated canonical
plans/streams and original tempo headers. These are targeting estimates, **not
physical timestamps**. All five have a constant tempo value across tempo
segments. Conversion uses original integer increment `512000 // (tempo // ppqn)`
and the candidate's nominal source-step interval88/44100; startup, callback
batching, native queue latency and actual emulator rate were not measured here.

| Record / feature | First-traversal feature windows (nominal s) | Short capture | First wrap/finish capture |
|---|---|---:|---:|
|7 high key100|0.827–0.907;2.378–2.468;4.032–4.150;5.686–5.796|10s|75s|
|8 zeroLEA|0.542–0.794;2.677–2.803;2.814–2.945, plus release|6s|66s|
|9 RR0|First pair3.661/3.666; same-key cluster5.006/5.229 through5.615|10s|90s|
|14 fast LFO|0.648–5.071;8.393–10.655;29.277–31.719|35s|57s|
|61 pingpong|Starts0.021; first long low-key23 gate8.855–12.834|15s|56s (no score loop)|

The extended captures cover the **first wrap and resumed feature**, not another
entire steady traversal. First boundaries:7=68.630s,8=60.492s,9=82.181s,
14=49.797s. Observe own loop/status in the actual run rather than treating these
estimates as proof the wrap occurred. Record7's key100 variant is intro-only.

Record61 has no steady stream and no score loop. Its last note starts at the
47.508s score boundary; its gate runs to51.487s. The final key26 fitted release
reaches−60dB after about2.014s in the existing host fit. The scheduler explicitly
drains active gates after nonloop end, so a48s cutoff would miss completion.
56s leaves room for the final gate and that release estimate. Stop/replay can
provide a lifecycle check; do not invent a loop test for a nonloop source.

For61, the initial higher-key34 layers reach pingpong reversal within their
first gate. A15s short capture also includes the slower low-key23 layers'
reverse segments in the first long gate;10s would miss those later reversals.
These reversal locations are approximate sample/pitch geometry, not actual
SPU trace measurements.

`capture_windows.py` reproduces bounded windows and checks canonical file hashes
from each compile report. `capture-windows.json` records the source hashes and
additional full-steady traversal end estimates. Inputs are canonical
`shared-plans.json`, `first.sfsc`, `stream-profile.json`, plus authenticated
original BGM tempo headers. The region61 release fact comes from canonical
`keyfits.json`; nonloop gate drain is in `srwf_layer_clock.c:slc_step`.
No existing sources, media, or user-facing tests were changed.
