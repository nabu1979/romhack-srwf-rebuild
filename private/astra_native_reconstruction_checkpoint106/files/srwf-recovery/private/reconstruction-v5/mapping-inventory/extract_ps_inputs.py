"""Read-only local CHDv5/ISO9660 extraction through unchanged libchdr.
No game bytes are embedded; only two explicitly named original files are written.
"""
import ctypes as c
import hashlib
import json
from pathlib import Path
import struct
import zipfile

ROOT=Path(__file__).resolve().parent
SS=ROOT.parents[1]/"ss-recovered"
EXPECTED={
 'BGM.BIN':'300343dea35f96a1787fcd37d2880bd4553698b0cdb33307e7087cef7581b5fb',
 'SLPS_017.27':'8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d',
}
source=ROOT/'downloads/Super Robot Taisen F (JP).chd'
with zipfile.ZipFile(ROOT/'downloads/ps-f.zip') as archive:
 assert archive.testzip() is None
 item=archive.getinfo(source.name)
 assert item.CRC==0x93151e3b and item.file_size==327228438
sha=hashlib.sha256(source.read_bytes()).hexdigest()
# Pin the observed recovered CHD for repeatability; extracted-file hashes above
# are independently pinned by the saved PS1_SOUND_CONTRACT.md.
assert sha=='4ec1cda36f4ae69394ca8e6a54ac759737bc059dd4d3432524afdc7caeda2937'
header=source.open('rb').read(124)
assert header[:8]==b'MComprHD' and struct.unpack_from('>II',header,8)==(124,5)
hunkbytes,unitbytes=struct.unpack_from('>II',header,56)
assert (hunkbytes,unitbytes)==(19584,2448)
lib=c.CDLL(str(SS/'toolchain/libchdr.so'))
lib.chd_open.argtypes=[c.c_char_p,c.c_int,c.c_void_p,c.POINTER(c.c_void_p)];lib.chd_open.restype=c.c_int
lib.chd_read.argtypes=[c.c_void_p,c.c_uint32,c.c_void_p];lib.chd_read.restype=c.c_int
lib.chd_close.argtypes=[c.c_void_p]
handle=c.c_void_p();assert lib.chd_open(str(source).encode(),1,None,c.byref(handle))==0
buf=c.create_string_buffer(hunkbytes); cache={}
def sector(lba):
 h,idx=divmod(lba,hunkbytes//unitbytes)
 if h not in cache:
  err=lib.chd_read(handle,h,buf)
  if err:raise RuntimeError(f'libchdr CRC/decode failure hunk {h}: {err}')
  cache[h]=buf.raw
 raw=cache[h][idx*unitbytes:(idx+1)*unitbytes]
 if raw[15]==1:return raw[16:2064]
 if raw[15]==2 and raw[16:20]==raw[20:24] and not raw[18]&32:return raw[24:2072]
 raise ValueError(f'Not a 2048-byte data sector: {lba}')
def block(lba,size):
 return b''.join(sector(n) for n in range(lba,lba+(size+2047)//2048))[:size]
def dual32(data,pos):
 a=struct.unpack_from('<I',data,pos)[0];b=struct.unpack_from('>I',data,pos+4)[0]
 assert a==b;return a

def record(data):
 return {'extent':dual32(data,2),'size':dual32(data,10),'directory':bool(data[25]&2),'name':data[33:33+data[32]].decode('ascii')}
def entries(lba,size):
 data=block(lba,size);pos=0
 while pos<len(data):
  length=data[pos]
  if not length:pos=((pos//2048)+1)*2048;continue
  assert length>=34 and pos+length<=len(data)
  yield record(data[pos:pos+length]);pos+=length
pvd=sector(16);assert pvd[:7]==b'\x01CD001\x01'
r=record(pvd[156:190]);output=ROOT/'inputs/ps-f/files';output.mkdir(parents=True,exist_ok=True)
found={}; stack=[('',r)]
while stack:
 prefix,d=stack.pop()
 for x in entries(d['extent'],d['size']):
  if x['name'] in ('\x00','\x01'):continue
  name=x['name'].split(';')[0];relative=prefix+name
  if x['directory']:stack.append((relative+'/',x));continue
  if name not in EXPECTED:continue
  assert name not in found,f'duplicate {name}'
  raw=block(x['extent'],x['size']);got=hashlib.sha256(raw).hexdigest();assert got==EXPECTED[name],(name,got)
  target=output/name
  if target.exists():assert target.read_bytes()==raw
  else:target.write_bytes(raw)
  found[name]={'path':str(target),'disc_path':relative,'extent_lba':x['extent'],'bytes':x['size'],'sha256':got}
assert set(found)==set(EXPECTED)
lib.chd_close(handle)
report={'source_chd_sha256':sha,'zip_crc32':'93151e3b','zip_crc_verified':True,'libchdr_commit':'47d794151b2b64f6aba60304e6480f4f5a2bc24b','libchdr_crc_enabled':True,'read_hunks':len(cache),'original_files':found,'external_writes':False}
(ROOT/'INPUT_RECOVERY.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
