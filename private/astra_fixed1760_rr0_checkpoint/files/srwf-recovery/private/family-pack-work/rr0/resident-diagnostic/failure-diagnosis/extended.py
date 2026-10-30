"""Exact linked dynamic-positive-ENVX reproduction and isolated-build regression.
Observations are explicit synthetic legal positive-release inputs, not an ADSR
emulation claim. Native Flush itself samples these values into record+6.
"""
from pathlib import Path
import argparse
import hashlib
import inspect
import json
import sys

P = Path(__file__).resolve().parent
D = P.parent
sys.path.insert(0, str(P))
import diagnose as d
t = d.t


class DynamicSPU(t.SPU):
    def read(self, a):
        if 0x1f801c00 <= a < 0x1f801d80 and a & 15 == 12:
            self.sync()
            v = (a - 0x1f801c0c) // 16
            on = max((s for s, x in self.onsets if x == v), default=-1)
            off = max((s for s, x in self.offs if x == v), default=-1)
            if off > on:
                # Continually positive and decreasing across native Flushes.
                # The test explicitly supplies zero only in its quiet phase.
                value = max(1, 0x3000 - (self.now // 768 - off) // 16) if self.hold_release else 0
                self.release_observations.append((v, value))
                return value
        return super().read(a)


def compile_offsets(build, out):
    t.P = out
    source = inspect.getsource(t.offsets)
    extra = {
        'strict.adapter': 'offsetof(struct lsp_policy,adapter)',
        'strict.failure': 'offsetof(struct lsp_policy,failure)',
        'strict.failed_id': 'offsetof(struct lsp_policy,failed_id)',
        'strict.failed_generation': 'offsetof(struct lsp_policy,failed_generation)',
        'native.fault': 'offsetof(struct snv_binding,fault)',
        **{'layer.' + k: 'offsetof(struct sln_adapter,' + k + ')' for k in ('fault', 'unresolved', 'dropped', 'last_id', 'tails')},
        'base.fault': 'offsetof(struct lp2_player,base)+offsetof(struct lp_player,fault)',
        's.released': 'offsetof(struct rra_slot,released)',
        'srt.record': 'offsetof(struct srt_token,record)',
        'srt.valid': 'offsetof(struct srt_token,valid)',
        'srt.note': 'offsetof(struct srt_token,note)',
    }
    needle = "src=P/'offsets.c'"
    assert source.count(needle) == 1
    source = source.replace(needle, 'fields.update(' + repr(extra) + ');' + needle)
    exec(compile(source, '<extended-diagnostic-offset-compiler>', 'exec'), t.__dict__)
    return t.offsets(build)


def attach(m):
    m.lpr()
    m.tick_number = 0
    p = m.sy['player']; strict = m.get(p + m.offsets['io.context']); a = m.get(strict + m.offsets['strict.adapter'])
    m.watch = {
        strict + m.offsets['strict.failure']: 'strict.failure',
        m.sy['native'] + m.offsets['native.fault']: 'native.fault',
        a + m.offsets['layer.fault']: 'layer.fault',
        a + m.offsets['layer.unresolved']: 'layer.unresolved',
        p + m.offsets['base.fault']: 'base.fault',
        m._lpr_address + 31: 'lpr.fault',
        m.sy['rrd_diagnostics'] + 44: 'rrd.fault',
        m.sy['rrd_sidecar'] + m.offsets['a.errors']: 'rra.errors',
        m.sy['rrd_sidecar'] + m.offsets['a.failed']: 'rra.failed',
    }
    names = ('lp2_callback', 'slp2_native_refresh', 'sln_refresh_calculated', 'sln_reap_calculated',
             'sln_on', 'sln_off', 'rrd_musical_off', 'rrd_note_committed', 'snv_apply',
             'snv_note_off', 'snv_note_on_calculated', 'srt_stop_capture_locked',
             'srt_owned_locked', 'srt_apply_locked', 'lsp_step', 'lsp_stop', 'released_same_bank')
    m.entries = {m.sy[name]: name for name in names if name in m.sy}
    m.trace_enabled = True
    m.spu.__class__ = DynamicSPU
    m.spu.hold_release = True
    m.spu.release_observations = []


def pending(m):
    return [v for v in range(24) if m.slot(v, 's.force_pending', 1)]


def diffs(m):
    out = []
    for v in pending(m):
        token = m.sy['rrd_sidecar'] + m.offsets['a.slots'] + v * m.offsets['slot.size'] + m.offsets['s.released']
        record = token + m.offsets['srt.record']
        mismatch = [i for i in range(54) if m.get(record + i, 1) != m.get(t.REC + 54 * v + i, 1)]
        out.append(dict(voice=v, note=m.get(token + m.offsets['srt.note']),
                        differing_record_offsets=mismatch,
                        captured_envx=m.get(record + 6, 2), current_envx=m.get(t.REC + 54 * v + 6, 2),
                        koff_consumed=m.slot(v, 's.koff_consumed', 1)))
    return out


def dynamic(m, ticks):
    attach(m)
    rows = []
    for i in range(ticks):
        m.tick_number = i + 1
        m.tick(4)
        row = dict(tick=i + 1, lpr=m.lpr(), rrd=m.diag(), state=m.snapshot(),
                   pending=diffs(m), forces=m.adapter('forces'))
        rows.append(row)
        print('DYNAMIC', json.dumps(row), flush=True)
        if row['lpr']['fault']:
            break
    positive = list(m.spu.release_observations)
    if not rows[-1]['lpr']['fault']:
        assert rows[-1]['lpr']['source_steps'] > 100
        assert len({value for _, value in positive}) > 2 and all(value > 0 for _, value in positive)
        assert not m.adapter('errors') and not m.diag()['fault']
        assert pending(m), 'Positive release must still retain its bank hazard'
        held = pending(m)
        # Disable only source dispatch, not Flush/tail service. Explicit zero
        # observations then allow the real quiescence predicate to retire holds.
        m.call('lpr_set_bound', (0,), align=0)
        m.spu.hold_release = False
        for i in range(4):
            m.tick_number += 1
            m.advance(16000)
            m.tick(4)
        assert all(v not in pending(m) for v in held)
        assert not m.adapter('errors') and not m.diag()['fault']
    return dict(status='REPRODUCED_DYNAMIC_ENVX_FROZEN_FAILURE' if rows[-1]['lpr']['fault'] else 'PASS_DYNAMIC_ENVX_POSITIVE_HOLD_ZERO_QUIET',
                ticks=rows, transitions=m.transitions, trace=list(m.trace),
                positive_release_observations=len(positive), distinct_positive_envx=len({x for _, x in positive}),
                pending_after_zero=pending(m))


def run():
    ap = argparse.ArgumentParser(); ap.add_argument('--build', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--regressions', action='store_true')
    ap.add_argument('--ticks', type=int, default=40); args = ap.parse_args()
    build = args.build.resolve(); out = args.out.resolve()
    assert P in out.parents, 'New diagnosis outputs only'
    out.mkdir(parents=True, exist_ok=True)
    ofs = compile_offsets(build, out)
    t.RRVM = d.DiagnosisVM
    m = t.boot(build, 4, ofs)
    base = m.clone()
    result = dynamic(m, args.ticks)
    result.update(resident_sha256=m.meta['resident_sha256'], elf_sha256=m.meta['elf_sha256'],
                  candidate_identity=m.meta['candidate_identity'],
                  script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  diagnosis_source_sha256=hashlib.sha256((P/'diagnose.py').read_bytes()).hexdigest(),
                  limits=['Explicit changing-positive release ENVX observations, actual native Flush and frozen/new linked predicates.',
                          'Synthetic RAM/SPU/timer/BIOS endpoints; no actual DuckStation/audio/WCET evidence or media writes.'])
    (out/'dynamic-envx.json').write_text(json.dumps(result, indent=2)+'\n')
    print(result['status'], flush=True)
    if args.regressions:
        m = base.clone()
        for _ in range(8): m.tick(4)
        assert m.lpr()['source_steps'] == 66 and not m.lpr()['fault']
        rows = []
        for align in (0, 4): rows.extend(t.focused(m, align))
        rows.append(t.prebind_foreign(m)); rows.append(t.prebind_native_generation(m))
        assert len(rows) == 39
        report = dict(status='PASS_NEW_ENVX_BUILD_39_LINKED_REGRESSIONS', cases=rows,
                      resident_sha256=m.meta['resident_sha256'], candidate_identity=m.meta['candidate_identity'],
                      script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      baseline_test_sha256=hashlib.sha256((D/'tests/test_resident.py').read_bytes()).hexdigest(),
                      limits=result['limits'])
        (out/'regressions.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report['status'], flush=True)


if __name__ == '__main__': run()
