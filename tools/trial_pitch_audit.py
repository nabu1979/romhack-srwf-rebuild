#!/usr/bin/env python3
"""Compare parsed source-driver pitch registers with compensated target onset pitch.
This isolates tuning, not modulation, envelope, hardware interpolation or fidelity.
"""
import json,math,hashlib
from pathlib import Path

def scsp_rate(reg):
 octave=(reg>>11)&15
 if octave>=8:octave-=16
 return 2**octave*(1+(reg&1023)/1024)
def main():
 root=Path('srwf-work/private');events=json.loads((root/'converted_mio_trial/events.json').read_text());ins=json.loads((root/'converted_mio_trial/instruments.json').read_text());plan=json.loads((root/'ss_envelope_plan.json').read_text());sem=json.loads((root/'ss_control_semantics.json').read_text());states={n['event_order']:n for n in sem['note_snapshots']};notes={n['event_order']:n for n in events['notes']};rows=[]
 for n in plan['notes']:
  e=notes[n['event_order']];s=ins['samples'][e['sample_id']]['resample_plan'];ratio=s['ratio_numerator']/s['ratio_denominator'];bend=states[n['event_order']]['bend_semitones'];target=e['spu_pitch_register']/4096/ratio*2**(bend/12);source=scsp_rate(n['source_pitch_register']);rows.append(dict(event_order=e['event_order'],source_rate=source,compensated_target_rate=target,error_cents=1200*math.log2(target/source)))
 report=dict(scope='source static-table onset vs ideal host bend on compensated target; excludes subsequent SPU bend rounding/LFO/hardware',notes=len(rows),mean_abs_cents=sum(abs(r['error_cents']) for r in rows)/len(rows),max_abs_cents=max(abs(r['error_cents']) for r in rows),rows=rows)
 (root/'trial_pitch_audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='rows'}))
if __name__=='__main__':main()
