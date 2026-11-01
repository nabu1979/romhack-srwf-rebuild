#!/usr/bin/env python3
"""Read only SPU registers from DuckStation state schema 92; never export SPU RAM."""
import argparse,ctypes,hashlib,json,struct
from pathlib import Path
SCHEMA_SOURCE_SHA256='275e0971a5d5ce6bd04da98ef77eba5329be914a3d70a7605903edb8ebe8006d'

def inspect(raw):
 if len(raw)<216 or raw[:4]!=b'DUCC' or struct.unpack_from('<I',raw,4)[0]!=92:raise ValueError('only schema 92 supported')
 kind,compressed,size,offset=struct.unpack_from('<4I',raw,200)
 if kind!=2 or not 0<size<64*1024*1024 or offset+compressed!=len(raw):raise ValueError('unexpected compressed state geometry')
 lib=ctypes.CDLL('libzstd.so.1');lib.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];lib.ZSTD_decompress.restype=ctypes.c_size_t
 dst=ctypes.create_string_buffer(size)
 if lib.ZSTD_decompress(dst,size,raw[offset:],compressed)!=size:raise ValueError('decompression')
 data=dst.raw;marker=b'\x03\0\0\0SPU'
 if data.count(marker)!=1:raise ValueError('ambiguous SPU marker')
 start=data.index(marker)+len(marker)
 # DoCompatibleState<false>: fixed header174, serialized reverb buffers1536,
 # resample position4. VolumeSweep POD16, VolumeEnvelope POD12, Voice139.
 out=dict(state_sha256=hashlib.sha256(raw).hexdigest(),schema=92,control=struct.unpack_from('<H',data,start+4)[0],reverb_mask=struct.unpack_from('<I',data,start+92)[0],reverb_volume=struct.unpack_from('<hh',data,start+104),voices=[])
 for voice in range(24):
  p=start+1714+139*voice;regs=struct.unpack_from('<8H',data,p+2);phase=data[p+133]
  if phase>4:raise ValueError('voice layout validation failed')
  out['voices'].append(dict(voice=voice,left=regs[0],right=regs[1],pitch=regs[2],start_address_units8=regs[3],adsr1=regs[4],adsr2=regs[5],envelope=regs[6],repeat_address_units8=regs[7],phase=phase,current_address_units8=struct.unpack_from('<H',data,p)[0]))
 out['limits']=['Registers are one saved instant, not a KON history or audible voice isolation.','Source layout reviewed against DuckStation src/core/spu.cpp SHA256 '+SCHEMA_SOURCE_SHA256+'.','Only schema92 and the stated POD sizes are supported; code identity of the game must be checked separately.']
 return out

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('state',type=Path);a=p.parse_args();print(json.dumps(inspect(a.state.read_bytes()),indent=2))
if __name__=='__main__':main()
