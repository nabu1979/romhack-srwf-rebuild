"""Isolated normal-mode source tempo state; NOT a runtime scheduler.

The caller supplies the current segment and residual Q8 snapshot explicitly.
No claim about startup ISR phase, elapsed wall time, or note/voice scheduling.
"""
from dataclasses import dataclass

U32 = 0xffffffff


def bounded(value, lo, hi, label):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(label)
    return value


def increment(tempo, ppqn):
    bounded(tempo, 200000, 1500000, 'tempo')
    bounded(ppqn, 24, 960, 'ppqn')
    quotient = tempo // ppqn
    result = 512000 // quotient
    if quotient > 65535 or result > 65535:
        raise ValueError('DIVU overflow')
    return result


@dataclass(frozen=True)
class Segment:
    duration_ticks: int
    tempo: int


class TempoState:
    """Explicit snapshot of an active looping tempo stream in normal mode.

    One step = one eligible invocation of the native tempo update path, not an
    assertion that every timer interrupt reaches this path. The note loop has
    no reset operation here. No-loop exhaustion and tempo overrides are outside
    this fixture's deliberately narrow scope.
    """
    def __init__(self, segments, *, ppqn, loop_index, current_index, remaining_q8):
        self.segments = tuple(segments)
        if not self.segments:
            raise ValueError('empty segments')
        bounded(ppqn, 24, 960, 'ppqn')
        for s in self.segments:
            # Reject overflowing duration<<8 rather than silently model an
            # unvalidated source overflow case.
            bounded(s.duration_ticks, 0, U32 >> 8, 'duration')
            increment(s.tempo, ppqn)
        self.ppqn = ppqn
        self.loop_index = bounded(loop_index, 0, len(self.segments)-1, 'loop index')
        self.current_index = bounded(current_index, 0, len(self.segments)-1, 'current index')
        self.remaining_q8 = bounded(remaining_q8, 0, U32, 'residual snapshot')
        self.current_increment = increment(self.segments[current_index].tempo, ppqn)

    def step(self):
        old_increment = self.current_increment
        before = self.remaining_q8
        borrowed = before < old_increment
        self.remaining_q8 = (before - old_increment) & U32
        if borrowed:
            nxt = self.current_index + 1
            self.current_index = self.loop_index if nxt == len(self.segments) else nxt
            segment = self.segments[self.current_index]
            # Source MOVE replaces underflow; it does not add the next delta.
            self.remaining_q8 = segment.duration_ticks << 8
            self.current_increment = increment(segment.tempo, self.ppqn)
        return dict(transition=borrowed, segment=self.current_index,
                    decrement_q8=old_increment,
                    note_path_increment_q8=self.current_increment,
                    remaining_q8=self.remaining_q8)
