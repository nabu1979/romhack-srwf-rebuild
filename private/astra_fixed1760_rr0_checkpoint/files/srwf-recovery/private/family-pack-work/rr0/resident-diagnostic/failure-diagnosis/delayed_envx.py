"""Same exact linked harness, ENVX unchanged at first KOFF Flush then evolves.
This schedule isolates the GUI-observed established-baseline failure branch.
"""
from pathlib import Path
import hashlib
import json
import sys
import extended as e


class DelayedSPU(e.DynamicSPU):
    def read(self, a):
        if 0x1f801c00 <= a < 0x1f801d80 and a & 15 == 12:
            self.sync()
            v = (a - 0x1f801c0c) // 16
            on = max((s for s, x in self.onsets if x == v), default=-1)
            off = max((s for s, x in self.offs if x == v), default=-1)
            if off > on:
                if not hasattr(self, 'first_release_flush'): self.first_release_flush = {}
                serial = getattr(self, 'flush_serial', 0)
                first = self.first_release_flush.setdefault((v, off), serial)
                if not self.hold_release: value = 0
                elif serial == first: value = 0x4000
                else: value = max(1, 0x3000 - 0x100 * (serial - first - 1))
                self.release_observations.append((v, value))
                return value
        return e.t.SPU.read(self, a)


OriginalVM = e.d.DiagnosisVM
class DelayedVM(OriginalVM):
    def step(self):
        if self.pc == 0x800fdcc8:
            self.spu.flush_serial = getattr(self.spu, 'flush_serial', 0) + 1
        return super().step()


if __name__ == '__main__':
    e.DynamicSPU = DelayedSPU
    e.d.DiagnosisVM = DelayedVM
    e.run()
    out = Path(sys.argv[sys.argv.index('--out') + 1])
    path = out / 'dynamic-envx.json'
    result = json.loads(path.read_text())
    result['envx_schedule'] = 'first actual KOFF Flush unchanged0x4000, next0x3000 then decreases0x100/Flush until explicitzero'
    result['schedule_script_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    path.write_text(json.dumps(result, indent=2)+'\n')
