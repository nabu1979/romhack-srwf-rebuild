"""Unlinked leaf callback prototype. Does not configure or acknowledge any IRQ.
No game code or media generated; caller supplies disposable RAM addresses.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'srwf-code-recovery/tools'))
from psf_resident_loader import Asm

def generate(base, state):
    assert base % 4 == state % 4 == 0
    assert 0x80200000 <= base < 0x80800000 and 0x80200000 <= state <= 0x807fffe8
    a=Asm(base)
    a.add('sp','sp',-16)
    for r,o in [('t0',0),('t1',4),('t2',8)]: a.sw(r,o,'sp')
    a.li('t0',state)
    # [enabled,generation,expected_generation,inflight,ticks]; owner pre-hook disables first.
    a.load('t1',0,'t0');a.li('t2',1);a.b(5,'t1','t2','return')
    a.load('t1',4,'t0');a.load('t2',8,'t0');a.b(5,'t1','t2','return')
    a.load('t1',12,'t0');a.b(5,'t1','zero','return')
    a.li('t1',1);a.sw('t1',12,'t0')
    a.load('t1',16,'t0');a.li('t2',-1);a.b(4,'t1','t2','done')
    a.add('t1','t1',1);a.sw('t1',16,'t0')
    a.label('done');a.sw('zero',12,'t0')
    a.label('return')
    for r,o in [('t0',0),('t1',4),('t2',8)]:a.load(r,o,'sp')
    a.add('sp','sp',16);a.jr('ra')
    blob=a.finish()
    assert not (base < state+20 and state < base+len(blob)), 'code/state overlap'
    return blob,a
