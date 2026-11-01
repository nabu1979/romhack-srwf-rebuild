#!/usr/bin/env python3
"""Read the identified private stage13 candidate; does not resume or edit a state."""
import argparse,ctypes,hashlib,json,struct
from pathlib import Path
import inspect_redesign02_cd as cd
CORE='3c14e21172c0604a941a188bdc52f160711f3e78c154457484aeeecb4cacaa9a'
BUILD='a9e059b41c5bca393a67dd8e24c1c85bc671a9a751fa4279c79403730bcb0991'
def inspect(raw,core,build):
 previous=(cd.fixed.reader.CORE_SHA,cd.fixed.reader.BUILD_SHA)
 cd.fixed.reader.CORE_SHA=CORE;cd.fixed.reader.BUILD_SHA=BUILD
 try:result=cd.inspect(raw,core,build)
 finally:cd.fixed.reader.CORE_SHA,cd.fixed.reader.BUILD_SHA=previous
 _,compressed,size,offset=struct.unpack_from('<4I',raw,200)
 lib=ctypes.CDLL('libzstd.so.1');lib.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];lib.ZSTD_decompress.restype=ctypes.c_size_t
 dst=ctypes.create_string_buffer(size)
 if lib.ZSTD_decompress(dst,size,raw[offset:],compressed)!=size:raise ValueError('decompression')
 data=dst.raw;start=data.index(b'\x03\0\0\0Bus')+71
 address=json.loads(build)['symbols']['srwf_main_ticks']&0x1fffffff
 posted,taken,peak=struct.unpack_from('<3I',data,start+address)
 result['main_ticks']=dict(posted=posted,taken=taken,pending=(posted-taken)&0xffffffff,max_pending_since_boot=peak)
 result['limits']+=['Queue maximum includes startup and idle; it is not the maximum during active music alone.','The native code-window checks are finite checks, not verification of every RAM byte.']
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('state','core','build'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();print(json.dumps(inspect(a.state.read_bytes(),a.core.read_bytes(),a.build.read_bytes()),indent=2))
if __name__=='__main__':main()
