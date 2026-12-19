"""Check conservative release lemma against pinned-source scalar clock law."""
from pathlib import Path
import sys,json
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path[:0]=[str(ROOT/'srwf-code-recovery/tools'),str(ROOT/'srwf-recovery/private/astra-common-converter/envelope')]
from common_envelope import _clock_pattern
from ss_reference_envelope import advance
rows=[]
for rate,gap in [(12,128),(18,16)]:
 period,offsets=_clock_pattern(rate,0)
 gaps=[b-a for a,b in zip(offsets,offsets[1:]+(offsets[0]+period,))]
 assert max(gaps)<=gap
 incs=[advance(0,rate,0,False,s)for s in offsets]
 assert min(incs)>=1
 # Every possible initial clock phase in this periodic rate law. Sample a
 # complete two periods directly; the proven periodic count extends forever.
 cases=0
 for phase in range(period):
  level=0
  for age in range(1,2*period+1):
   level=advance(level,rate,0,False,phase+age)
   lower=max(0,age//gap-1)
   assert level>=lower
   cases+=1
 rows.append(dict(rate=rate,clock_period=period,maximum_gap=max(gaps),minimum_increment=min(incs),checked_phase_age_pairs=cases))
(P/'release-bound-tests.json').write_text(json.dumps(dict(status='PASS_CLOCK_AND_LOWER_BOUND_LEMMA',rows=rows),indent=2)+'\n');print(rows)
