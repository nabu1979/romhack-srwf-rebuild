#!/usr/bin/env python3
"""Read native CD progress from a REDESIGN02 snapshot; never resume or edit it."""
import argparse,ctypes,json,struct
from pathlib import Path
import inspect_redesign02_state as fixed

def inspect(raw,core,build):
 result=fixed.reader.inspect(raw,core,build)
 _,compressed,size,offset=struct.unpack_from('<4I',raw,200)
 lib=ctypes.CDLL('libzstd.so.1');lib.ZSTD_decompress.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t];lib.ZSTD_decompress.restype=ctypes.c_size_t
 dst=ctypes.create_string_buffer(size)
 if lib.ZSTD_decompress(dst,size,raw[offset:],compressed)!=size:raise ValueError('decompression')
 data=dst.raw;start=data.index(b'\x03\0\0\0Bus')+71;ram=data[start:start+0x800000]
 def word(address,signed=False):return struct.unpack_from('<i' if signed else '<I',ram,address&0x1fffffff)[0]
 handle=result['native']['load_handle']
 cd=dict(requested_sectors=word(0x8012efc4),destination=word(0x8012efc8),write_pointer=word(0x8012efcc),read_mode=word(0x8012efd0),words_per_sector=word(0x8012efd4),remaining_or_error=word(0x8012efd8,True),last_activity_vsync=word(0x8012efdc),read_started_vsync=word(0x8012efe0),next_expected_lba=word(0x8012efe4))
 if handle<8:
  base=0x801467d0+36*handle
  cd.update(slot_retry_counter=word(base+8),archive_offset=word(base+16),requested_bytes=word(base+24))
 result['cd']=cd
 result['limits']+=['Native CD counter meanings follow original F read worker and callback; a negative remaining value does not alone distinguish sector mismatch from device error.', 'A retry counter is cumulative for the selected request; compare matched snapshots before interpreting progress.']
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('state','core','build'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();print(json.dumps(inspect(a.state.read_bytes(),a.core.read_bytes(),a.build.read_bytes()),indent=2))
if __name__=='__main__':main()
