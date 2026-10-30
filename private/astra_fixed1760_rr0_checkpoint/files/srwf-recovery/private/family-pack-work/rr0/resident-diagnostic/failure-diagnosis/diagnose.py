"""Read-only frozen-resident failure reproduction in the linked synthetic VM.
Writes only authored diagnostics, offset constants, and count/identity reports.
No media, original bytes, state dump, waveform, or runtime source is modified.
"""
from pathlib import Path
import collections
import hashlib
import inspect
import json
import sys

P = Path(__file__).resolve().parent
D = P.parent
sys.path.insert(0, str(D / 'tests'))
import test_resident as t


class DiagnosisVM(t.RRVM):
    def __init__(self, build):
        super().__init__(build)
        self.trace_enabled = False
        self.trace = collections.deque(maxlen=300)
        self.returns = {}
        self.watch = {}
        self.transitions = []
        self.entries = {}

    def put(self, a, v, size=4):
        if getattr(self, 'trace_enabled', False) and a in self.watch:
            old = self.get(a, size)
            if old != v:
                self.transitions.append(dict(field=self.watch[a], old=old, new=v,
                                             pc=self.pc, tick=self.tick_number))
        return super().put(a, v, size)

    def step(self):
        if self.trace_enabled:
            if self.pc in self.returns:
                names = self.returns.pop(self.pc)
                for name in names:
                    self.trace.append(dict(kind='return', name=name, result=t.signed(self.r[2]),
                                           tick=self.tick_number, state=self.snapshot()))
            if self.pc in self.entries:
                name = self.entries[self.pc]
                self.trace.append(dict(kind='enter', name=name, args=self.r[4:8],
                                       tick=self.tick_number, state=self.snapshot()))
                self.returns.setdefault(self.r[31], []).append(name)
        return super().step()

    def snapshot(self):
        p = self.sy['player']
        n = self.sy['native']
        strict = self.get(p + self.offsets['io.context'])
        a = self.get(strict + self.offsets['strict.adapter'])
        result = dict(strict_failure=self.get(strict + self.offsets['strict.failure'], 1),
                      failed_id=self.get(strict + self.offsets['strict.failed_id']),
                      failed_generation=self.get(strict + self.offsets['strict.failed_generation']),
                      native_fault=self.get(n + self.offsets['native.fault'], 1),
                      layer_fault=self.get(a + self.offsets['layer.fault'], 1),
                      layer_unresolved=self.get(a + self.offsets['layer.unresolved'], 1),
                      layer_dropped=self.get(a + self.offsets['layer.dropped']),
                      layer_last_id=self.get(a + self.offsets['layer.last_id']),
                      base_fault=self.get(p + self.offsets['base.fault'], 1),
                      rrd_fault=self.diag()['fault'],
                      rra_errors=self.adapter('errors'),
                      rra_failed=self.adapter('failed', 1),
                      rra_unknown=self.adapter('unknown_force', 1))
        result['live_ids'] = t.live_ids(self)
        result['layer_live_ids'] = [self.get(a + self.offsets['layer.notes'] + v * self.offsets['note.size'])
                                   for v in range(24)
                                   if self.get(a + self.offsets['layer.notes'] + v * self.offsets['note.size'] + self.offsets['note.live'], 1)]
        return result


def compile_offsets(build):
    # Reuse the exact existing ABI compiler, redirect ALL outputs to this new dir.
    t.P = P
    source = inspect.getsource(t.offsets)
    extra = {
        'strict.adapter': 'offsetof(struct lsp_policy,adapter)',
        'strict.failure': 'offsetof(struct lsp_policy,failure)',
        'strict.failed_id': 'offsetof(struct lsp_policy,failed_id)',
        'strict.failed_generation': 'offsetof(struct lsp_policy,failed_generation)',
        'native.fault': 'offsetof(struct snv_binding,fault)',
        **{'layer.' + k: 'offsetof(struct sln_adapter,' + k + ')' for k in ('fault', 'unresolved', 'dropped', 'last_id')},
        'base.fault': 'offsetof(struct lp2_player,base)+offsetof(struct lp_player,fault)',
    }
    needle = "src=P/'offsets.c'"
    assert source.count(needle) == 1
    source = source.replace(needle, 'fields.update(' + repr(extra) + ');' + needle)
    exec(compile(source, '<diagnostic-offset-compiler>', 'exec'), t.__dict__)
    return t.offsets(build)


def run():
    global m
    build = D / 'build-compact9-final'
    ofs = compile_offsets(build)
    t.RRVM = DiagnosisVM
    m = t.boot(build, 4, ofs)
    m.lpr()  # Cache getter before instrumenting; no getters interrupt guest code.
    m.tick_number = 0
    p = m.sy['player']
    strict = m.get(p + ofs['io.context'])
    a = m.get(strict + ofs['strict.adapter'])
    m.watch = {
        strict + ofs['strict.failure']: 'strict.failure',
        m.sy['native'] + ofs['native.fault']: 'native.fault',
        a + ofs['layer.fault']: 'layer.fault',
        a + ofs['layer.unresolved']: 'layer.unresolved',
        p + ofs['base.fault']: 'base.fault',
        m._lpr_address + 31: 'lpr.fault',
        m.sy['rrd_diagnostics'] + 44: 'rrd.fault',
    }
    names = ('lp2_callback', 'slp2_native_refresh', 'sln_refresh_calculated',
             'sln_reap_calculated', 'sln_on', 'sln_off', 'rrd_musical_off',
             'rrd_note_committed', 'snv_apply', 'snv_note_off',
             'snv_note_on_calculated', 'srt_stop_capture_locked',
             'srt_owned_locked', 'srt_apply_locked', 'lsp_step', 'lsp_stop')
    m.entries = {m.sy[name]: name for name in names if name in m.sy}
    m.trace_enabled = True
    rows = []
    for i in range(40):
        m.tick_number = i + 1
        before = len(m.executed)
        m.tick(4)
        row = dict(tick=i + 1, instructions=len(m.executed) - before,
                   lpr=m.lpr(), rrd=m.diag(), state=m.snapshot(),
                   hardware_onset_count=len(m.spu.onsets),
                   hardware_off_count=len(m.spu.offs))
        rows.append(row)
        print(json.dumps(row), flush=True)
        if row['lpr']['fault']:
            break
    result = dict(status='REPRODUCED_FROZEN_LINKED_SOURCE_FAULT' if rows[-1]['lpr']['fault'] else 'NO_FAULT_IN_40_NATIVE_TICKS',
                  resident_sha256=m.meta['resident_sha256'], candidate_identity=m.meta['candidate_identity'],
                  fault_transitions=m.transitions, ticks=rows, trace=list(m.trace),
                  diagnostic_addresses={name: address for address, name in m.watch.items()},
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  limits=['Actual frozen linked resident plus authenticated native instructions, synthetic RAM/SPU/timer/BIOS endpoints.',
                          'One supplied timer master tick per interpreted instruction, not DuckStation cycle/audio/WCET evidence.',
                          'No binary/media/runtime-source changes or RAM export.'])
    (P / 'diagnosis.json').write_text(json.dumps(result, indent=2) + '\n')
    print(result['status'], flush=True)


if __name__ == '__main__':
    run()
