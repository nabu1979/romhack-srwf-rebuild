import importlib.util,json
from pathlib import Path
p=str(Path(__file__).resolve().parent.parent / 'interval_bound.py')
s=importlib.util.spec_from_file_location('ib',p);x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
def conservative_gain(n,extra):
 rid=n['region'];r=x.regions[rid];z=x.routes[rid]
 first=n['tick']-extra/x.samples_per_tick
 last=n['end_tick']+(n['release_full_bound']+2*extra)/x.samples_per_tick
 prior=[c['combined']for c in x.controls if c['channel']==n['channel'] and c['tick']<first]
 inside=[c['combined']for c in x.controls if c['channel']==n['channel'] and first<=c['tick']<=last]
 combined=max([prior[-1] if prior else 127]+inside)
 v=x.driver_v220_velocity(n['velocity'],*x.velocity_table(x.d['tone'],z['velocity_table_index']))
 tl=x.driver_v220_total_level(v,z['total_level'],x.d['bank']['instruments'][r['source_program']]['volume_bias'],combined)['scsp_total_level']
 return combined,tl
x.gains_at=conservative_gain
for e in (0,735,1470,2940,4410):
 r=x.calculate(e);print(e,r['maximum_mixs2_absolute_bound'],r['maxima_by_first_then_five_steady'],r['below_unsaturated_limit_723'],flush=True)
