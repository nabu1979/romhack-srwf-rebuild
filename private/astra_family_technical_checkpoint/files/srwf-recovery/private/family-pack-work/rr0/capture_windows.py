"""Read-only bounded capture targeting from authenticated canonical F assets.
No runtime/media changes; output timings are nominal source-clock estimates.
"""
from pathlib import Path
import hashlib, json, struct, sys
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'srwf-code-recovery/tools'))
from layer_score import decode
from source_tempo_state import increment


def sha(data): return hashlib.sha256(data).hexdigest()


def main():
    raw = (ROOT / 'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN').read_bytes()
    assert sha(raw) == '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'
    candidates = ROOT / 'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache'
    short = {7: 10, 8: 6, 9: 10, 14: 35, 61: 15}
    extended = {7: 75, 8: 66, 9: 90, 14: 57, 61: 56}
    rows = []
    for record in (7, 8, 9, 14, 61):
        path = candidates / f'record-{record}'
        report = json.loads((path / 'compile-report.json').read_text())
        def load(name):
            data = (path / name).read_bytes()
            assert sha(data) == report['files'][name]['sha256']
            return data
        plans = json.loads(load('shared-plans.json'))
        header, _ = decode(load('first.sfsc'), profile=json.loads(load('stream-profile.json')))
        _, sequence, _, _ = struct.unpack_from('>4I', raw, record*16)
        count, pointer = struct.unpack_from('>HI', raw, sequence)
        assert count == 1
        base = sequence + pointer
        ppqn, nt, normal, _ = struct.unpack_from('>4H', raw, base)
        tempos = list(struct.iter_unpack('>II', raw[base+8:base+normal]))
        assert len(tempos) == nt and len({tempo for _, tempo in tempos}) == 1
        inc = increment(tempos[0][1], ppqn)
        seconds_per_tick = (256 / inc) * (88 / 44100)
        regions = plans['first']['regions']
        def target(note):
            region = regions[note['region_id']]
            return ((record == 7 and note['key'] == 100) or
                    (record == 8 and region['pcm_frames'] == 0) or
                    (record == 9 and note['region_id'] in (0, 9)) or
                    (record == 14 and region.get('source_region_id') == 13) or
                    (record == 61 and region['loop_mode'] == 'pingpong'))
        notes = [note for note in plans['first']['notes'] if target(note)]
        # Bounded feature windows, not a score/event payload.
        selected = notes if record in (7, 8, 14) else notes[:8]
        windows = [dict(region=n['region_id'], key=n['key'],
                        onset_nominal_s=round(n['tick']*seconds_per_tick, 3),
                        gate_end_nominal_s=round((n['tick']+n['duration'])*seconds_per_tick, 3))
                   for n in selected]
        row = dict(record=record, feature_layer_notes=len(notes), increment_q8=inc,
                   first_feature_windows=windows,
                   feature_short_capture_seconds=short[record],
                   first_wrap_or_nonloop_finish_capture_seconds=extended[record],
                   first_score_boundary_nominal_s=round(header['end_tick']*seconds_per_tick, 3),
                   score_loop=header['loop_start_tick'] is not None,
                   latest_feature_gate_end_nominal_s=round(max(n['tick']+n['duration']for n in notes)*seconds_per_tick, 3),
                   inputs_sha256={name:report['files'][name]['sha256'] for name in ('shared-plans.json','first.sfsc','stream-profile.json')})
        if row['score_loop']:
            row['first_full_steady_traversal_end_nominal_s'] = round((2*header['end_tick']-header['loop_start_tick'])*seconds_per_tick, 3)
        rows.append(row)
    result = dict(scope='Finite internal capture targeting; no actual physical timestamps or acceptance',
                  source_bgm_sha256=sha(raw),
                  timing='Uniform per-record source tempos; exact integer increment law, nominal88/44100 seconds per eligible source step; callback quantization/startup/queue latency not measured',
                  extended_capture_meaning='First score wrap plus resumed feature, not one entire additional steady traversal;61 has no score loop and includes final gates/tail margin',
                  rows=rows)
    out = Path(__file__).with_name('capture-windows.json')
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
