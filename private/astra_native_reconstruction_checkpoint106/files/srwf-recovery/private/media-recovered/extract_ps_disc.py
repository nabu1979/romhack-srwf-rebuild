"""Private original-only CHDv5 to BIN recovery; never patches source media.
CRC-valid libchdr reads; exact published original SHA selects PCM byte order.
"""
import ctypes as c, hashlib, json, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'reconstruction-v5/mapping-inventory/downloads/Super Robot Taisen F (JP).chd'
LIB=ROOT/'ss-recovered/toolchain/libchdr.so'
OUT=Path(__file__).resolve().parent
EXPECTED='4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25'
if not __debug__:raise RuntimeError('Assertions required')
assert hashlib.sha256(SRC.read_bytes()).hexdigest()=='4ec1cda36f4ae69394ca8e6a54ac759737bc059dd4d3432524afdc7caeda2937'
assert not (OUT/'disc.bin').exists() and not (OUT/'disc.bin.partial').exists()
h=SRC.open('rb').read(124);assert h[:8]==b'MComprHD' and struct.unpack_from('>II',h,8)==(124,5)
assert struct.unpack_from('>II',h,56)==(19584,2448)
l=c.CDLL(str(LIB));l.chd_open.argtypes=[c.c_char_p,c.c_int,c.c_void_p,c.POINTER(c.c_void_p)];l.chd_read.argtypes=[c.c_void_p,c.c_uint32,c.c_void_p];l.chd_close.argtypes=[c.c_void_p]
l.chd_get_metadata.argtypes=[c.c_void_p,c.c_uint32,c.c_uint32,c.c_void_p,c.c_uint32,c.POINTER(c.c_uint32),c.POINTER(c.c_uint32),c.POINTER(c.c_uint8)]
handle=c.c_void_p();assert l.chd_open(str(SRC).encode(),1,None,c.byref(handle))==0
meta=[]
for i in range(2):
 b=c.create_string_buffer(1024);n=c.c_uint32();t=c.c_uint32();f=c.c_uint8()
 assert l.chd_get_metadata(handle,0,i,b,1024,c.byref(n),c.byref(t),c.byref(f))==0 and t.value==0x43485432
 meta.append(b.value.decode())
assert meta==['TRACK:1 TYPE:MODE2_RAW SUBTYPE:NONE FRAMES:214414 PREGAP:0 PGTYPE:MODE1 PGSUB:NONE POSTGAP:0','TRACK:2 TYPE:AUDIO SUBTYPE:NONE FRAMES:13650 PREGAP:150 PGTYPE:VAUDIO PGSUB:NONE POSTGAP:0']
buf=c.create_string_buffer(19584);last_hunk=-1;decoded=b'';hunks=0;direct=hashlib.sha256();swapped=hashlib.sha256()
with (OUT/'disc.bin.partial').open('xb') as out:
 for first,frames,audio in [(0,214414,False),(214416,13650,True)]:
  for frame in range(first,first+frames):
   hi,fi=divmod(frame,8)
   if hi!=last_hunk:
    result=l.chd_read(handle,hi,buf)
    if result:raise RuntimeError(f'CHD CRC/decode failure {hi}: {result}')
    hunks+=1;last_hunk=hi;decoded=buf.raw
   raw=decoded[fi*2448:fi*2448+2352]
   if audio:
    sw=bytearray(raw);sw[0::2]=raw[1::2];sw[1::2]=raw[0::2]
   else:sw=raw
   direct.update(raw);swapped.update(sw);out.write(raw)
l.chd_close(handle)
d=direct.hexdigest();s=swapped.hexdigest();assert EXPECTED in (d,s),(d,s)
if d!=EXPECTED:
 with (OUT/'disc.bin.partial').open('r+b') as f:
  f.seek(214414*2352);raw=f.read();sw=bytearray(raw);sw[0::2]=raw[1::2];sw[1::2]=raw[0::2];f.seek(214414*2352);f.write(sw)
assert (OUT/'disc.bin.partial').stat().st_size==228064*2352
assert hashlib.sha256((OUT/'disc.bin.partial').read_bytes()).hexdigest()==EXPECTED
(OUT/'disc.bin.partial').rename(OUT/'disc.bin')
(OUT/'disc.cue').write_text('FILE "disc.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 47:38:64\n    INDEX 01 47:40:64\n')
r={'status':'PASS_EXACT_ORIGINAL','source_chd_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'source_unchanged':True,'metadata':meta,'hunks_crc_verified':hunks,'raw_bytes':228064*2352,'raw_sha256':EXPECTED,'chd_audio_byteswap_for_bin':d!=EXPECTED,'libchdr_sha256':hashlib.sha256(LIB.read_bytes()).hexdigest(),'external_uploads':False}
(OUT/'RECOVERY.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
