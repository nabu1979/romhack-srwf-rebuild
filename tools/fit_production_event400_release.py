"""Finite release-only search: preserve accepted attack/sustain/gain/gate."""
import runpy,json
from pathlib import Path
import numpy as np
from ss_spu_event400_fit import phase,thresholds,FS
P=Path(__file__).resolve().parent.parent
x=runpy.run_path(str(P/'tools/diagnose_production_event400.py'))
ref,out,gate=x['ref'],x['out'],x['gate'];initial=round(out[gate-1]*32767)
source_release=thresholds(ref[gate:]/ref[gate],False);baseline_release=thresholds(out[gate:]/out[gate],False)
base_rmse=float(np.mean((out[gate:]-ref[gate:])**2)**.5);end_error=abs(baseline_release['0.001']-source_release['0.001'])
rows=[]
for sh in range(27):
 for ex in (False,True):
  y=phase(len(ref)-gate,initial,sh,0,True,ex);th=thresholds(y/y[0],False)
  rows.append(dict(adsr2=hex((x['a2']&~63)|(int(ex)<<5)|sh),shift=sh,exponential=ex,release_rmse=float(np.mean((y-ref[gate:])**2)**.5),whole_curve_rmse=float(np.mean((np.concatenate((out[:gate],y))-ref)**2)**.5),thresholds_s=th,end_error_s=None if th['0.001'] is None else abs(th['0.001']-source_release['0.001']),mid_error_s=None if th['0.1'] is None else abs(th['0.1']-source_release['0.1'])))
assert len(rows)==54 and len({r['adsr2']for r in rows})==54
assert abs(next(r['release_rmse']for r in rows if r['adsr2']==hex(x['a2']))-base_rmse)<1e-12
best=min(rows,key=lambda r:r['release_rmse'])
feasible=[r for r in rows if r['end_error_s'] is not None and r['end_error_s']<=end_error+1/FS]
constrained=min(feasible,key=lambda r:r['release_rmse'])
report=dict(event_order=400,current_adsr1=hex(x['a1']),current_adsr2=hex(x['a2']),source_release=source_release,current_release=baseline_release,current_release_rmse=base_rmse,current_end_error_s=end_error,candidates=len(rows),unconstrained_best=best,end_nonregression_best=constrained,improves_shape_without_harming_end=constrained['release_rmse']<base_rmse-1e-9,attack_sustain_gain_unchanged=True,limits=['One event at actual TL44 and gate; release-only exhaustive54 model shapes, no gain fit.','No target SPU capture; current phase model limitations persist.','Full ADSR joint optimization not performed; other gates/keys/instruments not covered.'],rows=rows)
(P/'private/production_release_search.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items()if k!='rows'},indent=2))
