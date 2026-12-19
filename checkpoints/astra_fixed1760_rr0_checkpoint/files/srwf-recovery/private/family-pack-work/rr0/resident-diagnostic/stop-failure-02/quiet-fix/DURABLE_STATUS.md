# Observed SE reassignment: bounded physical-quiet fallback

2026-10-30 UTC. **NEW REVIEWED/LINKED CANDIDATE; focused18/host/review/39 regression
PASS; ONE AUTHORIZED VERIFIED MEDIA03; NO GUI/PRODUCTION ADOPTION.** All media01/media02 and prior
frozen source/build/test inventories are preserved. This report supersedes only
an incorrect test expectation; it does not excuse the real media02 errors.

## Actual evidence and reproduced exception

Media02 normal No16 passed scoretick8740 with153 certified KONs/137 natural
releases/errors0. After two UI Stop activations, own counter report showed
RRAerrors199/failed1/unknown0; RRDfault1; next source onsetID3628 failed strict
reason2, nativefault0/unresolved0/drop0. Full bounded transcription is
`../actual-counters.json`; first-vs-second input causality was not observed.

`../owner33-report.json` reproduces the mechanism on authenticated original native
SE frontend/allocator/Flush instructions: a previously consumed bank1 release
physical slot is naturally allocated to VAB0/owner33. That invalidates the old
post-Stop tail WRITE token. The old adapter wrongly made that expected allocator
reuse fatal; RRD fault then rejected the next successfully allocated source note.
No voice/epoch/allocator metadata was forced. The actual F main SE manager uses
native SEQ at0x80055D20/55D54, not a direct owner33 call; this reproducer proves
legal native cross-bank reuse, not the unobserved GUI feedback's precise owner.

## Protocol correction: SoundTest Stop is a fade

The old media02 protocol wrongly required SoundTest Stop to halt source updates
and unpin/free the bank. The original UI Stop handler enqueues0x0501007F.
Original MAIN+native ramps finish at state0x81/volume0, **without** native
Stop/SeqClose/VabClose. The actual linked new prototype confirms this at137
callbacks/source1144 with every fault0 and bound1/loaded1/stop_requested0.
Thus continuing score/pins after one Stop is intentional original fade policy,
not proof of a missed input or leak. Repeating Stop while fading is not a remedy.
The real RRA errors remain a separate implementation defect, reproduced above.

Next GUI protocol must use ONE Stop, observe native fade/audio level/volume0 and
error0 (bound1 may remain); then ONE same-cue Play and ONE Next+Play original cue
for actual native Close/reload flow. Do not add an engine-wide force stop to make
a mistaken test pass. Direct API hardStop/Close remain separately tested.

## Narrow implementation, no new handoff producer

NEW source only under this directory:
- `src/rr0_native_adapter.c`: if the retained valid post-Stop token's session,
  contexts and shadow generation match, but a strictly higher observed allocator
  epoch replaced the physical voice, treat it as WAIT, not a score error. Keep
  bank dirty/force_pending. Never normalize owner/VAB/epoch into the strict token.
- `generation-guard/rr0_bank_generations.c/.h`: append one READ-ONLY helper using
  EXISTING global ordinary-Flush receipts. CURRENT physical epoch must have a
  consumed OFF strictly later than its latest ON; no native/HW pending triggers,
  native inactive/zero auto fields, stable epoch/ON/OFF serial/owner/VAB baseline,
  >=8fresh qualified conservative samples, IRQ9off and synchronized ENVX0.
  Only then may the old physical bank hazard clear. It also handles an old
  unconsumed KOFF, but only after the current assignment's own OFF proves quiet.

No foreign Stop/shadow/record/mask write; original strict srt write authority is
unchanged. No new hook, timer, IRQ, active polling, global reset, producer or
allocator/free-policy change. Old sample memory stays pinned until actual
physical Off; metadata reuse or a merely consumed replacement KON never frees it.
Positive new-KON handoff was investigated but is NOT implemented/required here:
KeyOn preserves repeat address, so arbitrary differentVAB alone is insufficient.

## Supported normal-SE liveness and bounded limitations

Authenticated original SEcache0 has57 pSEQ, all finite EndOfTrack and every On
has explicit Off; only volume/pan controllers, no sequence loop controls. Native
F main SEPlay arguments at0x80055D54 are(mode1,loops1). All39 tones have finite
release-rate settings (none31/infinite). Count/hash-only supporting summary is
`../menu-se-liveness-summary.json`; full parsed score metadata remains private.

A current foreign voice still active, pending, nonzeroENVX, stopped/unqualified
COUNT or missing consumption remains a bounded WAIT and retained allocation,
not fake silence. This does not certify arbitrary SE programs or wall-time
release duration. Foreign reassignment of a still-live RR0 OWNED token keeps its
existing conservative unknown guard; this fix targets observed post-Stop holds.

## Link/test state

Compact233472bytes, SHA71e6e2a210fbc4c85236896b5c55f0c9f97e6488ffc6c676fa29e138fa13e864.
Full65 same41 code objects,4067328bytes,126976bytes below4MiB;14 VAB refusals remain.
Only adapter+rbg objects changed;42other pre-link objects match media02 build.
Native scalar metadata remains33+loaderSetMem8=34;160index words/preimages pass.

-1129 adapter host groups normal+ASan/UB PASS; only new stale-epoch test expectation
 changes from fatal to WAIT+error0+bankretained. Frozen tests remain unchanged.
- Independent Terra review:12 adversarial helper groups normal+ASan/UB and all46
 unchanged generic bank/free groups normal+ASan/UB PASS. Pending replacement,
 sameFlushON/OFF, clock stop/wrap/invalid, record rearm, epoch/owner/VAB changes,
 positiveENVX and producer fault retain safely.
-18 actual linked/native focused cases PASS: consumed/unconsumed old holds,
 cross-bank original SE API, no-quiet retention, current SEoff/ordinaryFlush/8/
 actualENVX0 retirement, source continues, directStop/Close/deferredfree; negative
 pending/sameFlushONOFF/newONserial/stoppedCOUNT. Native fade completion confirmed.
- Dynamic ENVX40ordinaryticks/334sourceupdates PASS. All39 prior actual linked/
 native lifecycle regressions PASS on the same71e6candidate, including both public
 stack alignments, Stop-only replay, actualVABfree/coalesce -> sameID/address/header
 OpenHead -> BodyPartly/TransCompleted -> generation2 -> freshRRD Play/onsets.
 Reports under `tests/`; no candidate source edits occurred after review/build.

Root separately authorized ONE corrected media03 after terminal tests. Loader19
cases, hook/index/source/asset/layout checks and fullsector reconstruction PASS;
233472byte core ends LBA214397 inside inherited blankspan,16blanksectors remain.
5960owned changed sectors and complete rawreadback PASS, originalinputs/01/02
remain unchanged. BIN SHA0d6618ae81381cf50129362d620656eed39c475b3e35bb256b04fc9462d0e445.
`../../media-03/NORMAL_BOOT_PROTOCOL.md` and countermap delivered root/GUI owner:
ONEStopfade -> ONEsameNo16Play -> ONENextNo17nativePlay, no repeatStop or helper
substitute. Actual next normalboot/audio/replay/native-cue-switch remains the root/
GUI owner's gate, not claimed by this preparation worker. NoGUI/repo/upload.
