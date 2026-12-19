"""Finite ideal PMON endpoint screen on authenticated private record14 metadata.

No generated audio, sample/bend arrays, native/runtime mutation, MMIO or media.
Rejecting this simple fixed-level construction does not reject all PMON designs.
"""
from pathlib import Path
import hashlib, json, math, sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
import verify_record14 as witness
from pmon_feasibility import pmon_pitch, exact_factor_interval, shared_factor_interval, exact_loop_arithmetic


def main():
    root=witness.ROOT
    inp=root/'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
    raw=(inp/'BGM.BIN').read_bytes();driver=(inp/'SDDRVS.TSK').read_bytes()
    assert witness.sha(raw)==witness.BGM_SHA and witness.sha(driver)==witness.DRIVER_SHA
    cache=root/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-14'
    compiled=json.loads((cache/'compile-report.json').read_text())
    for name in ('shared-plans.json','instruments.json'):
        data=(cache/name).read_bytes()
        assert witness.sha(data)==compiled['files'][name]['sha256']
    plans=json.loads((cache/'shared-plans.json').read_text())
    instruments=json.loads((cache/'instruments.json').read_text())
    region=plans['first']['regions'][13]
    assert (region['source_program'],region['unity_key'])==(11,84)
    ratio=instruments['samples'][13]['resample_plan']
    rn,rd=ratio['ratio_numerator'],ratio['ratio_denominator']
    source=witness.parse_record(raw,driver,14)
    assert source['bank']['instruments'][11]['pitchbend_range']==12
    notes=[n for n in plans['first']['notes']if n['region_id']==13]
    assert len(notes)==3 and all(n['key']==78 and n['channel']==12 for n in notes)
    controls=plans['first']['controls_and_flow']
    values={c['value']for c in controls if c.get('type')=='bend'and c.get('channel')==12
            and any(n['tick']<=c['tick']<n['tick']+n['duration']for n in notes)}
    values|={next(c['value']for c in reversed(controls)if c.get('type')=='bend'
                 and c.get('channel')==12 and c['tick']<=n['tick'])for n in notes}
    pairs={0:[],128:[]}
    for bend in sorted(values):
        reg=witness.source_pitch_register(driver,78,84,0,(bend-64)*4*12)
        unmod=witness.sample(witness.State(),witness.Config(31,1,0,0,0),reg,0)[1]['source_step_q14']
        base=witness.spu_pitch(unmod,rn,rd)
        for phase in pairs:
            step=witness.sample(witness.State(counter=phase),witness.Config(31,1,7,0,0),reg,0)[1]['source_step_q14']
            pairs[phase].append((base,witness.spu_pitch(step,rn,rd)))
    results=[]
    for phase,endpoints in pairs.items():
        intervals=[exact_factor_interval(b,t)for b,t in endpoints]
        assert all(i is not None for i in intervals)
        lo,hi=min(i[0]for i in intervals),max(i[1]for i in intervals)
        # Monotonic PMON: below every exact interval all errors can only improve
        # by increasing the factor; above all intervals decreasing is no worse.
        # Therefore this union hull contains a global minimax integer factor.
        best=min((max(abs(pmon_pitch(b,f-32768)-t)for b,t in endpoints),
                  sum(abs(pmon_pitch(b,f-32768)-t)for b,t in endpoints),f)
                 for f in range(lo,hi+1))
        factor=best[2]
        cents=max(abs(1200*math.log2(pmon_pitch(b,factor-32768)/t))for b,t in endpoints)
        results.append(dict(source_counter_half=phase,individual_exact_intervals=len(intervals),
            fixed_factor_exact_intersection=shared_factor_interval(endpoints),
            best_ideal_factor=factor,ideal_previous_voice_sample=factor-32768,
            max_absolute_pitch_error=best[0],sum_absolute_pitch_error=best[1],
            mismatched_endpoint_count=sum(pmon_pitch(b,factor-32768)!=t for b,t in endpoints),
            max_absolute_endpoint_cents=round(cents,6)))
    spu=P.parent.parent/'rr0/private-official-source/spu.cpp'
    assert witness.sha(spu.read_bytes())=='275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d'
    report=dict(status='FINITE_HOST_ONLY_IDEAL_FIXED_LEVEL_PMON_SCREEN',record=14,
        scope='First traversal three affected notes;98 distinct active bends including onsets',
        distinct_active_bends=len(values),endpoint_cases=sum(map(len,pairs.values())),
        assumed_base='Existing rounded unmodulated converted source pitch; no per-bend retuning policy',
        endpoint_results=results,loop_period_arithmetic_only=exact_loop_arithmetic(),
        source_sha256={'scsp_lfo.py':witness.sha((witness.A/'lfo/scsp_lfo.py').read_bytes()),
                       'spu.cpp':witness.sha(spu.read_bytes()),
                       'shared-plans.json':witness.sha((cache/'shared-plans.json').read_bytes()),
                       'instruments.json':witness.sha((cache/'instruments.json').read_bytes()),
                       'BGM.BIN':witness.BGM_SHA,'SDDRVS.TSK':witness.DRIVER_SHA},
        authored_sha256={n:witness.sha(p.read_bytes())for n,p in
            [('screen_record14.py',Path(__file__)),('pmon_feasibility.py',P.parent/'pmon_feasibility.py'),
             ('test_pmon_feasibility.py',P.parent/'test_pmon_feasibility.py')]},
        limits=['Ideal post-ADSR integer samples only; no ADPCM/Gaussian/ADSR waveform rendered or proven.',
                'No single fixed two-level factor exactly matches all tested bends under the stated natural-base assumption.',
                'Changing base-pitch mapping or bend-dependent modulator amplitude is a different construction, not excluded here.',
                '1024B block-aligned period arithmetic is not a validated sample bank or seamless-loop/phase guarantee.',
                'No adjacent pair, PMON-mask/allocator lifecycle, real sound, MMIO or production acceptance.'])
    out=P/'record14-ideal-report.json';out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ('status','distinct_active_bends','endpoint_cases','endpoint_results')},indent=2))

if __name__=='__main__':main()
