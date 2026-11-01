#!/usr/bin/env python3
"""Compare first-pass No.10 logical gates with live native-layer notes.

Offsets below were measured with player_layout_probe.c and the stage13 MIPS-I
header order. This reader is for this runtime ABI; remeasure after layout changes.
"""
import argparse,ctypes,hashlib,json,struct
from pathlib import Path
from inspect_f_candidate_voices import inspect

def audit(raw,core,build,core_sha,build_sha,plans,instruments,record=5):
    status=inspect(raw,core,build,core_sha,build_sha)
    if status['player']['record']!=record or not status['player']['bound']:
        raise ValueError('requested record must be bound')
    _,compressed,size,offset=struct.unpack_from('<4I',raw,200)
    z=ctypes.CDLL('libzstd.so.1')
    z.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
    z.ZSTD_decompress.restype=ctypes.c_size_t
    buf=ctypes.create_string_buffer(size)
    if z.ZSTD_decompress(buf,size,raw[offset:],compressed)!=size:raise ValueError('decompression')
    data=buf.raw;bus=data.index(b'\x03\0\0\0Bus')+71;ram=data[bus:bus+8388608]
    base=json.loads(build)['symbols']['player']&0x1fffffff
    loops,tick=struct.unpack_from('<2I',ram,base+772)
    if loops:raise ValueError('only first traversal supported; steady IDs differ')
    notes=json.loads(plans)['first']['notes'];samples=json.loads(instruments)['samples']
    live={struct.unpack_from('<I',ram,base+840+32*i)[0]
          for i in range(24) if ram[base+840+32*i+28]}
    gates=[]
    for i in range(32):
        ident,remain,active,layers,ch,key,released=struct.unpack_from('<Ii5B',ram,base+248+16*i)
        if not active or released or not layers:continue
        if not 1<=ident or ident+layers-1>len(notes):raise ValueError('unsupported gate identity/layers')
        for layer in range(layers):
            note_id=ident+layer;n=notes[note_id-1]
            if (n['channel'],n['key'])!=(ch,key):raise ValueError('plan/gate identity mismatch')
            gates.append(dict(id=note_id,key=key,channel=ch,sample=n['sample_id'],tick=n['tick'],
                              duration=n['duration'],remaining_q8=remain,
                              source_loop=samples[n['sample_id']]['source_geometry'][4],native_live=note_id in live))
    sha=lambda b:hashlib.sha256(b).hexdigest()
    return dict(state_sha256=status['state_sha256'],core_sha256=core_sha,build_sha256=build_sha,
                plans_sha256=sha(plans),instruments_sha256=sha(instruments),clock_tick=tick,
                logical_gates=gates,live_layer_note_ids=sorted(live),
                missing_forward=[x for x in gates if x['source_loop']=='forward' and not x['native_live']],
                cumulative_counters=dict(zip(('dropped','stolen'),struct.unpack_from('<2I',ram,base+4680))),
                limits=['Counters include earlier songs and ownership losses; stolen alone is not a missing-note count.',
                        'A logical gate is not proof of audible amplitude; one-shot samples may legitimately finish before gate-off.',
                        'Forward-loop absence identifies lost ownership at this instant, not the event that caused it.'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('state','core','build','plans','instruments','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--core-sha256',required=True);p.add_argument('--build-sha256',required=True)
    p.add_argument('--record',type=int,default=5)
    a=p.parse_args();result=audit(a.state.read_bytes(),a.core.read_bytes(),a.build.read_bytes(),
                               a.core_sha256,a.build_sha256,a.plans.read_bytes(),a.instruments.read_bytes(),a.record)
    with a.out.open('x')as f:json.dump(result,f,indent=2);f.write('\n')
if __name__=='__main__':main()
