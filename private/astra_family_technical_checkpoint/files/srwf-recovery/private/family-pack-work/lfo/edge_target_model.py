"""Pure absolute-deadline model for a future timer2 pitch-edge diagnostic.

No hardware access, installer or ownership grant. Absolute ticks are supplied
by a caller whose clock-unwrapping and IRQ-latency contract must be proved.
"""
from dataclasses import dataclass

TIMER_TICKS_PER_SPU_SAMPLE = 96
SQUARE_HALF_PERIOD_SAMPLES = 128
EDGE_TICKS = TIMER_TICKS_PER_SPU_SAMPLE * SQUARE_HALF_PERIOD_SAMPLES


def integer(x, low, high, label):
    if type(x) is not int or not low <= x <= high:
        raise ValueError(label)
    return x


def target_word(now, deadline, *, minimum_lead_ticks):
    """Return a future free-running16-bit compare target, never reset COUNT.

    A target already reached between the caller's COUNT read and TARGET write
    waits a full wrap. The minimum lead is therefore explicit, not guessed.
    The model does not prove that the requested lead exceeds native code cost.
    """
    integer(now, 0, 0x7fffffffffffffff, 'absolute now')
    integer(deadline, 0, 0x7fffffffffffffff, 'absolute deadline')
    integer(minimum_lead_ticks, 1, 65535, 'proven programming lead')
    delta = deadline - now
    if not minimum_lead_ticks <= delta <= 65535:
        raise ValueError('unsafe or unrepresentable next compare')
    return deadline & 65535


@dataclass(frozen=True)
class Edge:
    generation: int
    epoch: int
    voice: int
    deadline: int
    high: bool

    def validate(self):
        integer(self.generation, 1, 0xffffffff, 'generation')
        integer(self.epoch, 1, 0xffffffffffffffff, 'allocation epoch')
        integer(self.voice, 0, 23, 'voice')
        integer(self.deadline, 0, 0x7fffffffffffffff, 'absolute deadline')
        if type(self.high) is not bool:
            raise ValueError('square half')


def service(edge, now, *, current_generation, current_epoch,
            current_voice, committed_onset, allowed_lateness_ticks):
    """Return intent only. The real leaf must recheck composed native guards.

    Never catch up by bursting old pitch writes. An exceeded delivery contract
    is a terminal diagnostic failure, not permission to invent lost audio.
    The next deadline stays anchored to the previous deadline, not service time.
    """
    edge.validate()
    integer(now, 0, 0x7fffffffffffffff, 'absolute now')
    integer(allowed_lateness_ticks, 0, EDGE_TICKS - 1, 'delivery limit')
    if type(committed_onset) is not bool:
        raise ValueError('explicit normal-Flush onset witness')
    if (edge.generation, edge.epoch, edge.voice) != (current_generation,
                                                   current_epoch, current_voice):
        return {'status': 'STALE_NO_WRITE', 'next_edge': None}
    if not committed_onset:
        return {'status': 'PENDING_ONSET_NO_WRITE', 'next_edge': edge}
    if now < edge.deadline:
        return {'status': 'EARLY_NO_WRITE', 'next_edge': edge}
    late = now - edge.deadline
    if late > allowed_lateness_ticks:
        return {'status': 'MISSED_DEADLINE_NO_WRITE', 'next_edge': None,
                'lateness_ticks': late}
    nxt = Edge(edge.generation, edge.epoch, edge.voice,
               edge.deadline + EDGE_TICKS, not edge.high)
    return {'status': 'ONE_PITCH_INTENT', 'next_edge': nxt,
            'pitch_half_high': edge.high, 'lateness_ticks': late}
