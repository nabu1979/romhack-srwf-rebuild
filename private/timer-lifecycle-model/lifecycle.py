"""Code-only lifecycle model; no emulator, hardware, or game bytes."""
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Token:
    generation: int

@dataclass
class Lease:
    known_stopped: bool = False
    native_vblank: bool = False
    generation: int = 0
    owner: Token | None = None
    active_commit: bool = False
    pending: bool = False
    callback6: str | None = None
    mask: int = 0
    foreign_spu: tuple = ()
    own_voices: set = field(default_factory=set)
    events: list = field(default_factory=list)
    draining: bool = False

    def acquire(self, observed_generation):
        # Observation and commit recheck represented as distinct inputs.
        if (observed_generation != self.generation or not self.known_stopped
                or not self.native_vblank or self.pending or self.callback6 is not None
                or self.mask & 0x40 or self.owner is not None or self.draining):
            return None
        self.generation += 1
        self.owner = Token(self.generation)
        self.callback6 = 'owned'
        self.mask |= 0x40
        self.events.append('acquire')
        return self.owner

    def begin_commit(self, token):
        if token != self.owner or token is None or self.draining or self.active_commit:
            return False
        self.active_commit = True
        return True

    def finish_commit(self, token):
        if token != self.owner or not self.active_commit:
            return False
        self.active_commit = False
        return True

    def release(self, token):
        if token is None or token != self.owner:
            return False
        self.draining = True  # new ticks blocked even when native must wait
        if self.active_commit:
            return False
        self.own_voices.clear()
        self.events.append('return-own-voices')
        # No snapshot restoration: only our still-owned callback and mask bit.
        if self.callback6 == 'owned':
            self.callback6 = None
            self.mask &= ~0x40
        self.owner = None
        self.known_stopped = False
        self.generation += 1
        self.draining = False
        self.events.append('release')
        return True

    def native_change(self, callback, mask6):
        # Pre-hook contract: native operation cannot race an in-flight commit.
        if self.owner is not None and not self.release(self.owner):
            return False
        self.generation += 1
        self.known_stopped = False
        self.callback6 = callback
        self.mask = (self.mask & ~0x40) | (0x40 if mask6 else 0)
        self.events.append('native')
        return True
