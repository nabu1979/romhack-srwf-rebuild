"""Bounded single-owner source note/gate clock fixture, NOT a full scheduler.
Input events are already decoded, in wire order, with inter-event delta ticks.
Tempo logic, queue consumption, SCSP and allocator behavior are outside scope.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    tag: str
    delta_ticks: int
    duration_ticks: int | None = None


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('out-of-scope integer')


def loop_delta(marker_delta, event_delta):
    """0x554a accumulates marker delta before the following event delta.
    Does not rewind/restore controller, gate or tempo state.
    """
    _integer(marker_delta, 0, 255)
    _integer(event_delta, 0, 511)
    return marker_delta + event_delta


class NoteClock:
    """Explicit start snapshot, one owner, at most 32 gate timers.
    First event countdown is first delta<<8 unless explicit remaining supplied.
    A call receives old gate increment and post-tempo note increment separately.
    Inputs kept in a signed-safe range; unsupported 32-bit overflow is refused.
    No note emission is attempted until next_event identifies a queued event.
    End-of-input is a fixture boundary, not native end/stop command emulation.
    """
    def __init__(self, events, remaining=None):
        self.events = tuple(events)
        for event in self.events:
            if not isinstance(event, Event) or not isinstance(event.tag, str):
                raise ValueError('decoded Event required')
            _integer(event.delta_ticks, 0, 0x7fffff)
            if event.duration_ticks is not None:
                _integer(event.duration_ticks, 0, 0x7fffff)
        if remaining is None:
            remaining = self.events[0].delta_ticks << 8 if self.events else 0
        _integer(remaining, 0, 0x7fffffff)
        self.remaining = remaining
        self.next_event = 0
        self.gates = []  # separate timer identities: tag may be reused
        self.next_id = 0
        self.call = 0

    def snapshot(self):
        return dict(call=self.call, next_event=self.next_event, remaining=self.remaining,
                    gates=[dict(g) for g in self.gates])

    def step(self, old_increment, note_increment, *, paused=False, event_budget=100000):
        """One eligible owner update; emitted log is queue issue, not sound onset.
        Gates are processed first using old_increment; note countdown then uses
        note_increment (tempo may have changed between the two phases).
        Capacity/budget/overflow outside scope refuses without changing state.
        """
        _integer(old_increment, 1, 65535)
        _integer(note_increment, 1, 65535)
        _integer(event_budget, 1, 100000)
        gates = [dict(g) for g in self.gates]
        remaining, cursor, ident = self.remaining, self.next_event, self.next_id
        emitted = []
        if paused:
            return emitted
        kept = []
        for gate in gates:
            gate['remaining'] -= old_increment
            if gate['remaining'] <= 0:
                emitted.append(dict(type='off', tag=gate['tag'], id=gate['id']))
            else:
                kept.append(gate)
        gates = kept
        if cursor < len(self.events):
            # First test uses unsigned SUB borrow or zero; this bounded domain
            # has nonnegative entry remainder, so <=0 is precisely equivalent.
            remaining -= note_increment
            count = 0
            while remaining <= 0 and cursor < len(self.events):
                if count == event_budget:
                    raise ValueError('fixture event budget exceeded')
                event = self.events[cursor]
                emitted.append(dict(type='event', tag=event.tag, residual=remaining))
                if event.duration_ticks is not None:
                    if len(gates) >= 32:
                        raise ValueError('native timer exhaustion outside fixture')
                    ident += 1
                    gates.append(dict(id=ident, tag=event.tag,
                                      remaining=(event.duration_ticks << 8) + remaining))
                cursor += 1
                count += 1
                if cursor < len(self.events):
                    remaining += self.events[cursor].delta_ticks << 8
                    if not -65535 <= remaining <= 0x7fffffff:
                        raise ValueError('unsupported signed accumulator overflow')
        self.gates, self.remaining, self.next_event, self.next_id = gates, remaining, cursor, ident
        self.call += 1
        return emitted
