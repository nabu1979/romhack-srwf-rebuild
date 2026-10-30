# V4 segmented clock scout — closed result

2026-10-30. One private bounded trial, then unchanged-baseline cold boot and
clean close. **This candidate did not qualify the desired timing.** It recorded
373 matched bound-record14 samples, including 32 endpoint observations at or
beyond the half-period quality threshold, then stopped on an observed overflow.
The failed overflow bracket is not classified by workload; do not infer where
that overflow happened. These are this instrumented candidate's observations,
not a universal impossibility proof, future WCET, source-phase or audio verdict.

Independent model review: 34 groups/200 synthetic fixtures, 10 further boundary
cases, 19 exact loader cases. Generated scout SHA256
`7b0bcbfcbb66041beb6cc320f51f4eb686268e1f345af0ee89dde6e11c4ac349`;
composed resident `26103654f9b244586f86ad15ff5595178b3eb3361b0725ddeafd3b02aa5b842d`;
private media `950b48afc3801042f84a4983d77c95beb7574d8b8daffaf2e4e802c59b1ac84c`
was sector-reread against its postimage. No production/SPU hook was installed.

## Bounded runtime evidence

- Fresh process 02:06:35 UTC; No17 Play sent approximately 02:10:07. First
  manual scout snapshot was already terminal: active0, configured2, fault5
  OVERFLOW, services `0xEB2E`=60,206, stops1, overflow1, early0.
- The stable class requires the same nonzero session and record14/init1/bound1/
  busy0/fault0/custom_active1/trial_fault0 at previous rearm, entry and endpoint.
  It is matched bound-state sampling, not proof of continuous binding or source
  progression. Stable samples `0x175`=373; max entry `0xC743`=51,011, endpoint
  `0xC765`=51,045 timer /8 ticks; late `0x20`=32.
- Other class includes transition, uncertain and noncustom—not native-only:
  `0xE9B9`=59,833 samples, max entry `0x1F43`=8,003, endpoint `0x1F64`=8,036,
  late0. Stable plus other equals the 60,206 services; invalid total32.
  Counts and maxima are bounded observed samples, not instruction-cycle timing.
- After terminal, record14 quality15/init1/bound1/busy0/fault0 was observed;
  source steps `0x997`→`0x3F9E` between 02:11:49 and 02:12:30. This is
  post-terminal progress, not proof source advanced during the 373 samples.
- Terminal services remained stable at 02:12:45. `cleanup_pending=1`,
  `cleaned=0`; an inert own callback may have remained, so no unregister claim.
  Scout closed without saving state at 02:13:12.
- Unchanged baseline cold boot 02:14:20 reached native title/options and
  No17 record14 quality15/init1/bound1/fault0; ticks `1F2B`→`21CE`, source
  steps `1577`→`2B7D`. Clean close without state at 02:18:16; no DuckStation
  windows remained. No raw RAM export, savestate or media upload was made.

`runtime-media-v4/GUI_STATUS.json` records raw operator-transcribed scalars and
observation details. Do not run another variant merely to improve this result.
