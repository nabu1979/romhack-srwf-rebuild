#!/usr/bin/env python3
"""Self-authored one-note SEQ diagnostic. No archive or media writes.
This exercises the original SEQ player, NOT the custom full-song scheduler.
"""
import struct
from ps1_analysis_seq import parse

def vlq(n):
    if not 0 <= n <= 0xfffffff: raise ValueError('delta')
    out=[n&127];n>>=7
    while n:out.append((n&127)|128);n>>=7
    return bytes(reversed(out))

def build(program=0,key=60,velocity=64,gate_ticks=96):
    if any(not 0<=v<128 for v in (program,key,velocity)) or velocity==0 or gate_ticks<1:raise ValueError('note')
    # Native SEQ header, NOT Standard MIDI File. Meta end has no length byte.
    header=b'pQES'+struct.pack('>I H',1,96)+(500000).to_bytes(3,'big')+bytes((4,2))
    body=bytes((0,0xc0,program,0,0xb0,7,127,0,0xb0,10,64,0,0x90,key,velocity))
    body+=vlq(gate_ticks)+bytes((0x80,key,0))+vlq(96)+bytes((0xff,0x2f))
    seq=header+body
    seq+=bytes((-len(seq))%4) # VAB starts on a word boundary after SEQ end.
    result=parse(seq)
    assert result['ppqn']==96 and result['initial_tempo_us']==500000
    assert [e for e in result['events'] if e.get('status')==0x90]==[dict(tick=0,status=0x90,data=[key,velocity])]
    assert result['events'][-1]==dict(tick=gate_ticks+96,end=True)
    return seq

def record_preflight(seq,vh,vb,extent_bytes):
    """Report fit only. Padding must not alter VAB's logical body size."""
    if len(vh)<32 or vh[:4]!=b'pBAV' or struct.unpack_from('<I',vh,12)[0]!=len(vh)+len(vb):raise ValueError('VAB size')
    if 8+len(seq)+len(vh)>49152:raise ValueError('neighbor header boundary')
    required=8+len(seq)+len(vh)+len(vb)
    if required>extent_bytes:raise ValueError('record extent')
    return dict(vh_relative_from_record_start=8+len(seq),vb_relative_from_second_word=4+len(seq)+len(vh),required_bytes=required,unused_extent=extent_bytes-required)

if __name__=='__main__':
    q=build();print({'seq_bytes':len(q),'parsed':parse(q),'status':'format-only; no target record chosen; no media write'})
