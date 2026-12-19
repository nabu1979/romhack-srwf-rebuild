"""Isolated SDDRVS 2.20 channel bend-word model; no audio/runtime integration.
Source offsets 0x3026..30c2: range selected at bend reception, not per voice.
Units are 1/256 semitone; no PS1 pitch quantization or fidelity approximation.
"""
DRIVER_SHA256 = '59301df626b9d2ed95f6dfe2ea7a9241f3602338cda00012bda6b8b397a76da8'
BGM_SHA256 = '97730ba414106bc115bc431be096371562e403b5214b3334d44b2acd424b7131'


def bend_word(value14, range_code):
    """Exact signed ASR/add sequence for verified jump-table entries 0..13.
    Range 14/15 not established: refuse rather than reinterpret them.
    Python >> matches 68000 arithmetic right shift, including negative rounding.
    All intermediate values fit signed word for this bounded input.
    """
    if type(value14) is not int or not 0 <= value14 <= 16383:
        raise ValueError('14-bit bend required')
    if type(range_code) is not int or not 0 <= range_code <= 13:
        raise ValueError('unverified bend range')
    x = value14 - 8192
    if range_code == 0:
        return 0
    shifts = (0, 5, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 2, 1)
    x >>= shifts[range_code]
    if range_code in (3, 6, 12, 13):
        return x + (x >> 1)
    if range_code in (5, 10):
        return x + (x >> 2)
    if range_code == 7:
        half = x >> 1
        return x + half + (half >> 1)
    if range_code == 9:
        return x + (x >> 3)
    if range_code == 11:
        quarter = x >> 2
        return x + quarter + (quarter >> 1)
    return x


class BendState:
    """Fresh command01 defaults. Loop requires no reset or snapshot restore.
    Bank0 only; callers must refuse unresolved bank switches. CC1 is not bend.
    Program changes retain the already transformed channel bend word.
    """
    def __init__(self, ranges):
        if not ranges or len(ranges) > 128:
            raise ValueError('program count')
        self.ranges = tuple(ranges)
        if any(type(r) is not int or not 0 <= r <= 13 for r in ranges):
            raise ValueError('unverified bend range')
        self.programs = [0] * 16
        self.words = [0] * 16
        self.raw = [64] * 16

    @staticmethod
    def _channel(channel):
        if type(channel) is not int or not 0 <= channel < 16:
            raise ValueError('channel')

    def program(self, channel, value):
        self._channel(channel)
        if type(value) is not int or not 0 <= value < 128:
            raise ValueError('program byte')
        if value >= len(self.ranges):
            return False  # native invalid program retains prior setting
        self.programs[channel] = value
        return True

    def bend(self, channel, value):
        self._channel(channel)
        if type(value) is not int or not 0 <= value < 128:
            raise ValueError('compressed bend byte')
        self.raw[channel] = value
        self.words[channel] = bend_word(value << 7, self.ranges[self.programs[channel]])
        return self.words[channel]


def census(seq, bank):
    """Two traversals, gate-only diagnostic vs per-note-range/raw-bend model.
    Counts semantic offsets, not audible errors. Release tails and slot stealing
    deliberately excluded. Matching regions only, source notes counted once.
    """
    from ss_layer_plan import plan_loop_carry
    plans = plan_loop_carry(seq, bank)
    state = BendState([i['pitchbend_range'] & 15 for i in bank['instruments']])
    passes = [plans['first']]
    if plans['loop'] is not None:
        passes.append(plans['loop'])
    active = []
    results = []
    for traversal, plan in enumerate(passes):
        epoch = traversal * (seq['end_tick'] - seq.get('loop_start_tick', 0))
        notes = {n['event_order']: n for n in plan['notes']}
        timeline = [(e['event_order'], e) for e in plan['controls_and_flow']]
        timeline += [(order, dict(n, type='note')) for order, n in notes.items()]
        onset_diff = active_diff = checks = 0
        for _, event in sorted(timeline):
            now = epoch + event['tick']
            active = [n for n in active if n['due'] > now]
            channel = event.get('channel', 0)
            typ = event['type']
            if typ == 'program':
                state.program(channel, event['value'])
            elif typ == 'controller' and event['controller'] == 32 and event['value']:
                raise ValueError('unresolved external bank')
            elif typ == 'bend':
                state.bend(channel, event['value'])
                for n in active:
                    if n['channel'] == channel:
                        checks += 1
                        active_diff += state.words[channel] != bend_word(state.raw[channel] << 7, state.ranges[n['program']])
            elif typ == 'note':
                program = state.programs[channel]
                if program != event['program']:
                    raise ValueError('planner program mismatch')
                onset_diff += state.words[channel] != bend_word(state.raw[channel] << 7, state.ranges[program])
                active.append(dict(channel=channel, program=program, due=now + event['duration']))
        results.append(dict(traversal=traversal, source_notes=len(notes), onset_word_differences=onset_diff,
                            active_gate_checks=checks, active_gate_word_differences=active_diff))
    return results


def main():
    import argparse, hashlib, json, struct
    from pathlib import Path
    from ss_analysis_tones import inspect
    from ss_analysis_sequences import parse_stream
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = (args.root / 'private/inputs/ss-f/files/BGM.BIN').read_bytes()
    driver = (args.root / 'private/inputs/ss-f/files/SDDRVS.TSK').read_bytes()
    if hashlib.sha256(raw).hexdigest() != BGM_SHA256 or hashlib.sha256(driver).hexdigest() != DRIVER_SHA256:
        raise ValueError('source revision mismatch')
    rows = []
    for record in range(65):
        tone, seq_start, end, _ = struct.unpack_from('>4I', raw, record * 16)
        base = seq_start + struct.unpack_from('>I', raw, seq_start + 2)[0]
        seq = parse_stream(raw, base + struct.unpack_from('>H', raw, base + 4)[0], end)
        rows.append(dict(record=record, passes=census(seq, inspect(raw[tone:seq_start]))))
    report = dict(scope='Static bend-word mismatch census; two traversals, gates only, no audible/slot/fidelity claim',
                  driver_sha256=DRIVER_SHA256, bgm_sha256=BGM_SHA256, records=rows)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    changed = [r['record'] for r in rows if any(p['onset_word_differences'] or p['active_gate_word_differences'] for p in r['passes'])]
    print(json.dumps(dict(records=len(rows), differing_records=changed,
                         onset_word_differences=sum(p['onset_word_differences'] for r in rows for p in r['passes']),
                         active_gate_word_differences=sum(p['active_gate_word_differences'] for r in rows for p in r['passes']))))


if __name__ == '__main__':
    main()
