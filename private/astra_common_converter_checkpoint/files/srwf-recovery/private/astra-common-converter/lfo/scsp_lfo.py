"""Pinned-core integer LFO model. Explicit oscillator/noise state; no audio claim."""
from dataclasses import dataclass
from fractions import Fraction

ENCODING_VERSION = 1

@dataclass(frozen=True)
class Config:
    frequency: int
    pitch_wave: int
    pitch_depth: int
    amp_wave: int
    amp_depth: int
    reset: bool = False
    def __post_init__(self):
        if not (0 <= self.frequency < 32 and 0 <= self.pitch_wave < 4 and
                0 <= self.amp_wave < 4 and 0 <= self.pitch_depth < 8 and
                0 <= self.amp_depth < 8 and self.reset in (False, True)):
            raise ValueError('LFO configuration')

@dataclass(frozen=True)
class State:
    counter: int = 0
    timer: int = 1
    def __post_init__(self):
        if not (0 <= self.counter < 256 and 0 <= self.timer < 65536):
            raise ValueError('LFO state')

def decode(word):
    if not 0 <= word <= 65535: raise ValueError('hardware word')
    return Config(word >> 10 & 31, word >> 8 & 3, word >> 5 & 7,
                  word >> 3 & 3, word & 7, bool(word >> 15))

def period(frequency):
    if not 0 <= frequency < 32: raise ValueError('frequency')
    return (((8 - (frequency & 3)) << 7) >> (frequency >> 2)) - 4

def frequency_hz(frequency):
    return Fraction(44100, 256 * period(frequency))

def advance(state, config, samples):
    if not isinstance(samples, int) or samples < 0: raise ValueError('samples')
    if samples == 0: return state
    first = state.timer or 65536
    if samples < first:
        counter, timer = state.counter, first - samples
    else:
        p = period(config.frequency)
        count, remainder = divmod(samples - first, p)
        counter, timer = (state.counter + count + 1) & 255, p - remainder
    return State(0 if config.reset else counter, timer)

def signed_byte(n):
    return (n + 128) % 256 - 128

def pitch_add(config, counter, source_pitch, lfsr):
    if not (0 <= counter < 256 and 0 <= source_pitch <= 65535):
        raise ValueError('counter/source pitch')
    if not config.pitch_depth: return 0
    if config.pitch_wave == 0:
        raw = signed_byte(counter & 254)
    elif config.pitch_wave == 1:
        raw = -128 if counter & 128 else 126
    elif config.pitch_wave == 2:
        low = counter & 63
        if counter & 64: low = 63 - low
        if counter & 128: low ^= 127
        raw = signed_byte(low * 2)
    else:
        raw = signed_byte(lfsr & 254)
    return ((64 ^ ((source_pitch & 2047) >> 4)) * (raw >> (7-config.pitch_depth))) >> 6

def amp(config, counter, lfsr):
    if not 0 <= counter < 256: raise ValueError('counter')
    if not config.amp_depth: return 0
    if config.amp_wave == 0: raw = counter & 254
    elif config.amp_wave == 1: raw = 254 if counter & 128 else 0
    elif config.amp_wave == 2: raw = 2 * (255-counter if counter & 128 else counter)
    else: raw = lfsr & 254
    return raw >> (7-config.amp_depth)

def lfsr_step(lfsr):
    if not 0 <= lfsr <= 0xffffffff: raise ValueError('lfsr')
    return (lfsr >> 1) | ((((lfsr >> 5) ^ lfsr) & 1) << 16)

def sample(state, config, source_pitch, lfsr, enabled=True):
    if enabled not in (False,True): raise ValueError('enable')
    p = pitch_add(config, state.counter, source_pitch, lfsr) if enabled else 0
    after = advance(state, config, 1)
    a = amp(config, after.counter, lfsr_step(lfsr)) if enabled else 0
    step = (((1024 ^ (source_pitch & 2047)) + p) << (((source_pitch >> 11)&15)^8)) >> 4
    return after, dict(pitch_add=p, amp_attenuation=a, source_step_q14=step)

def spu_pitch(source_step_q14, numerator=1, denominator=1):
    if not (isinstance(source_step_q14,int) and source_step_q14>=0 and numerator>0 and denominator>0):
        raise ValueError('pitch ratio')
    num, den = source_step_q14*numerator, denominator*4
    if not den <= num <= den*16383:
        raise ValueError('outside nonzero SPU pitch range; no clamp')
    return (num+den//2)//den
