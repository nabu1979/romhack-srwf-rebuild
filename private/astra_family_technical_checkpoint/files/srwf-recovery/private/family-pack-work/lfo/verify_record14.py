"""Read-only private-source witness for the record14 cadence blocker.

Output contains hashes, counts and bounds only, never note/sample arrays.
No existing artifacts are modified. Run after test_cadence_probe.py.
"""
from pathlib import Path
from fractions import Fraction
from math import ceil
import argparse
import hashlib
import json
import sys

P = Path(__file__).resolve().parent
ROOT = P.parents[3]
A = ROOT / 'srwf-recovery/private/astra-common-converter'
sys.path[:0] = [str(A), str(A / 'lfo'), str(ROOT / 'srwf-code-recovery/tools')]
from cadence_probe import square_hold_report, phrase_bank_estimate, fraction
from scsp_lfo import Config, State, sample, spu_pitch
from common_pipeline import parse_record, BGM_SHA, DRIVER_SHA
from ss_envelope_plan import source_pitch_register


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if args.out.exists():
        raise ValueError('fresh report path required')
    inputs = ROOT / 'srwf-recovery/private/ss-recovered/inputs/ss-f/files'
    raw, driver = [(inputs / n).read_bytes() for n in ('BGM.BIN', 'SDDRVS.TSK')]
    assert sha(raw) == BGM_SHA and sha(driver) == DRIVER_SHA
    source = parse_record(raw, driver, 14)
    cache = ROOT / 'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-14'
    compile_report = json.loads((cache / 'compile-report.json').read_text())
    for name in ('shared-plans.json', 'instruments.json', 'profile.c', 'lfo-diagnostics.json'):
        data = (cache / name).read_bytes()
        assert sha(data) == compile_report['files'][name]['sha256']
        assert len(data) == compile_report['files'][name]['bytes']
    plans = json.loads((cache / 'shared-plans.json').read_text())
    instruments = json.loads((cache / 'instruments.json').read_text())
    region = plans['first']['regions'][13]
    assert (region['source_program'], region['unity_key'], region['loop_mode']) == (11, 84, 'forward')
    notes = [n for n in plans['first']['notes'] if n['region_id'] == 13]
    steady = [n for n in plans['loop']['notes'] if n['region_id'] == 13]
    assert len(notes) == len(steady) == 3
    assert all(n['key'] == 78 and n['channel'] == 12 for n in notes + steady)
    live_bends = [c for c in plans['first']['controls_and_flow']
                  if c.get('type') == 'bend' and c.get('channel') == 12
                  and any(n['tick'] <= c['tick'] < n['tick'] + n['duration'] for n in notes)]
    onset_bends = [next(c['value'] for c in reversed(plans['first']['controls_and_flow'])
                        if c.get('type') == 'bend' and c.get('channel') == 12
                        and c['tick'] <= n['tick']) for n in notes]
    values = sorted({b['value'] for b in live_bends} | set(onset_bends))
    assert values[0] == 0 and values[-1] == 109
    bend_range = source['bank']['instruments'][11]['pitchbend_range']
    assert bend_range == 12
    base = source_pitch_register(driver, 78, 84, 0, 0)
    cfg = Config(31, 1, 7, 0, 0)
    result = square_hold_report(31, 735)
    span = result['joint_period_samples']
    state = State()
    held = None
    unequal = 0
    ratio = instruments['samples'][13]['resample_plan']
    rn, rd = ratio['ratio_numerator'], ratio['ratio_denominator']
    for at in range(span):
        state, exact = sample(state, cfg, base, 0)
        if at % 735 == 0:
            held = exact
        unequal += (spu_pitch(exact['source_step_q14'], rn, rd)
                    != spu_pitch(held['source_step_q14'], rn, rd))
    assert unequal == result['mismatched_sign_samples']
    # Both immutable tempo entries use the same tempo. This is a nominal
    # score-duration estimate only, deliberately not the source IRQ schedule.
    tempos = {t[1] for t in source['tempos']}
    assert len(tempos) == 1
    tempo = tempos.pop()
    frames = [ceil(Fraction(n['duration'] * tempo * 44100,
                            source['ppqn'] * 1_000_000)) for n in notes]
    estimate = phrase_bank_estimate(frames, phases=256,
                                   existing_sample_bytes=compile_report['sample_bytes'])
    def raw_step(reg):
        return ((1024 ^ (reg & 2047)) << (((reg >> 11) & 15) ^ 8)) >> 4
    base_step = raw_step(base)
    bends = [source_pitch_register(driver, 78, 84, 0, (v - 64) * 4 * bend_range)
             for v in values]
    ratios = [Fraction(raw_step(p), base_step) for p in bends]
    report = dict(
        status='DEMONSTRATED_60HZ_CADENCE_LIMIT_NOT_AUDIO_ACCEPTANCE',
        record=14, source_program=11, source_region=13,
        first_affected_notes=len(notes), steady_affected_notes=len(steady),
        first_live_bend_events=len(live_bends),
        first_distinct_active_bends_including_onset=len(values),
        first_active_bend_range_including_onset=[values[0], values[-1]],
        source_pitch_at_neutral_bend=base,
        existing_sample_bytes=compile_report['sample_bytes'],
        cadence=result,
        pinned_model_differential=dict(samples=span,
            unequal_target_pitch_samples=unequal,
            report_count_matches_existing_validated_model=True),
        single_baked_wave_playback_ratio_extremes=[fraction(min(ratios)), fraction(max(ratios))],
        exhaustive_phase_phrase_estimate=estimate,
        constraints=[
            'The735-sample callback is a declaration from the runtime, not a measured SPU cadence.',
            'Even perfectly timed735-sample writes miss the majority of source square edges.',
            'A single premodulated sample played at varying pitch scales its modulation frequency with bend.',
            'Existing SLM_FIXED_SOURCE_TRAJECTORY explicitly refuses nonzero bend and active LFO.',
            '256 explicit phase variants of three gate-only pitch4096 phrases exceed SPU RAM; this construction cost is not an impossibility or storage lower-bound proof.',
            'One reset-phase phrase set is smaller but changes oscillator phase semantics, bakes score timing, needs release handling, and is not this driver or a drop-in fix.',
            'A generic faster callback alone is not exact; source square edges require the correct phase and delivery at128-sample boundaries.',
        ],
        decision='Keep record14 diagnostic. Do not mark fast-LFO support complete. A new edge-delivery mechanism or explicitly phase-approximated fixed-rate phrase renderer needs a separate implementation/quality decision; neither is silently selected here.',
        physical_timing_measured=False, game_audio_tested=False,
        source_hashes={
            'BGM.BIN': BGM_SHA, 'SDDRVS.TSK': DRIVER_SHA,
            'record14/compile-report.json': sha((cache / 'compile-report.json').read_bytes()),
            'record14/shared-plans.json': sha((cache / 'shared-plans.json').read_bytes()),
            'scsp_lfo.py': sha((A / 'lfo/scsp_lfo.py').read_bytes()),
            'source_metadata.c': sha((A / 'runtime_lfo_bridge/source_metadata.c').read_bytes()),
            'lfo_player.c': sha((A / 'runtime_lfo_player/lfo_player.c').read_bytes()),
        })
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'first_live_bend_events',
                     'first_distinct_active_bends_including_onset', 'pinned_model_differential',
                     'exhaustive_phase_phrase_estimate')}, indent=2))


if __name__ == '__main__':
    main()
