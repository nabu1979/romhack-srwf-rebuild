#!/usr/bin/env python3
"""Bounded scalar audit of approved core EG law versus earlier host timing.
No rendering, no emulator changes, no claim of physical hardware accuracy.
"""
import json,math,collections,pathlib,functools
@functools.lru_cache(None)
def phase_samples(raw,scale,attack,target):
    if attack and raw+scale>=32:return 0
    if raw==0:return None
    level=640 if attack else 0
    er=min(31,raw+scale);w=(24-min(24,er))>>1;adj=(er<24) and (er&1)
    for sc in range(1,3000000):
        xc=(sc^(sc-1))&(sc^1)
        if ((xc|(xc>>int(adj)))>>(w+int(adj)))&1:
            top=max(24,min(30,er));shift=((32-top)>>1)+(top&1&(sc>>(w+1)))
            level=max(0,min(1023,level+((~level if attack else 16)>>shift)))
        if (attack and level==0) or (not attack and level>=target):return sc
    raise ValueError('bounded audit did not finish')
def gain(level):return ((level&63)^127)/(2**((level>>6)+7))
def main():
    root=pathlib.Path('srwf-work');sem=json.loads((root/'private/ss_control_semantics.json').read_text());plan=json.loads((root/'private/ss_envelope_plan.json').read_text());notes={x['event_order']:x for x in plan['notes']};out=[]
    for n in sem['note_snapshots']:
        p=notes[n['event_order']];env=n['envelope'];octave=((p['source_pitch_register']>>11&15)^8)-8;scale=0 if env['key_rate_scale']==15 else max(0,min(15,env['key_rate_scale']+octave))
        a=phase_samples(env['attack'],scale,True,0);d=phase_samples(env['decay2'],scale,False,214);r=phase_samples(env['release'],scale,False,640)
        out.append(dict(event_order=n['event_order'],program=n['program'],key=p['key'],octave=octave,raw_attack=env['attack'],core_attack_s=None if a is None else a/44100,host_attack_s=p['reference_timing']['attack_complete_s'],core_decay20_s=None if d is None else d/44100,host_decay20_s=p['reference_timing']['decay_minus20db_s'],core_release60_s=None if r is None else r/44100,host_release60_s=p['reference_timing']['release_minus60db_s']))
    report=dict(status='SCALAR_APPROVED_CORE_LAW_COMPARISON_NOT_HARDWARE_MEASUREMENT',initial_attack_core_gain=gain(640),initial_attack_host_gain=383/1023,slow_attack_notes=sum(x['raw_attack']<31 for x in out),notes=out,limits='Global EG clock start phase fixed at sample1 for comparison; exact keyon phase may change a few sample clocks. Decay20 uses214 attenuation steps; later volume law is piecewise, not exact exponential.')
    (root/'private/reference_eg_comparison.json').write_text(json.dumps(report,indent=2));print('initial',report['initial_attack_core_gain'],report['initial_attack_host_gain']);print('slow',report['slow_attack_notes'])
    for prog in sorted({x['program'] for x in out}):
        ns=[x for x in out if x['program']==prog];n=ns[len(ns)//2];print(prog,len(ns),'AR',n['raw_attack'],'oct',n['octave'],'attack',n['core_attack_s'],n['host_attack_s'],'decay',n['core_decay20_s'],n['host_decay20_s'],'release',n['core_release60_s'],n['host_release60_s'])
if __name__=='__main__':main()
