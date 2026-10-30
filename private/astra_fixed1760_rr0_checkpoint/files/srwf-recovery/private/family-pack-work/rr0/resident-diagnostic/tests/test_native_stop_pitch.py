"""Authenticated original Stop/SeqClose/Flush pitch effects on synthetic RAM.
No resident glue, audio, original bytes or disassembly exported. Negative test:
software record pitch0 does NOT imply shadow or hardware pitch0 after Stop.
"""
from pathlib import Path
import hashlib,json,sys
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
sys.path.insert(0,str(ROOT/'srwf-recovery/repo/private/owned_commit_model'))
import native_flush
native_flush.EXE=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'
CTX=0x80610000;H=0x80611000;PROG=0x80612000;TONE=0x80613000;REC=0x80150a90;SHADOW=0x80150fc0

def fixture(owner):
 m=native_flush.Native();m.r[28]=0x80145184
 for base,n in[(REC,1296),(SHADOW,384),(0x80150fa0,24),(CTX,176)]:
  for i in range(n):m.put(base+i,0,1)
 m.put(0x801501f8+4*owner,CTX);m.put(CTX+0x26,1,1)
 for ch in range(16):m.put(CTX+96+2*ch,127,2)
 for off in(0x58,0x5a,0x5c,0x5e):m.put(CTX+off,127,2)
 for off,value in[(0x144,127),(0x146,127),(0x14e,1)]:m.put(0x80145820+off,value,2)
 m.put(0x801501f0,1<<owner);m.put(0x80150a7a,1,2);m.put(0x801512a9,1,1);m.put(0x80151272,128,2)
 m.put(0x801511ec,H);m.put(0x801511ac,PROG);m.put(0x80151234,TONE);m.put(H+18,128,2);m.put(H+24,127,1)
 for p in range(128):
  for off,value in[(0,1),(1,127),(4,64),(8,0)]:m.put(PROG+16*p+off,value,1)
 for off,value in[(0,1),(1,0),(2,127),(3,64),(4,60),(5,0),(6,0),(7,127),(22,1)]:m.put(TONE+off,value,1)
 m.put(TONE+16,0x27ff,2);m.put(TONE+18,0xcfaa,2);m.put(0x80151284,24,1);m.put(0x8012d4fc,0);m.put(0x8012cfdc,0x1f801c00);m.put(0x8012d0a8,0);m.put(0x801512b8,1,1)
 for i in range(12):m.put(0x8012d92c+2*i,32768,2)
 for i in range(128):m.put(0x8012d944+2*i,8192,2)
 for v in range(24):m.put(REC+54*v+16,0xffff,2)
 return m

def main():
 cases=[]
 for owner in range(5):
  for key in(36,60,72):
   for close in(False,True):
    m=fixture(owner);m.run(0x800fea48,(owner,1,0,key,127,64));mask=m.r[2];assert mask and not mask&(mask-1);v=mask.bit_length()-1;pitch=0x1f801c04+16*v
    m.run(0x800fdcc8);before=m.mmio.get((pitch,2));assert before and m.get(REC+54*v+4,2)==before and m.get(SHADOW+16*v+4,2)==before
    m.run(0x800fb898,(owner,));assert m.get(REC+54*v+4,2)==0 and m.get(REC+54*v+29,1)==0
    if close:m.run(0x800f72b4,(owner,))
    m.run(0x800fdcc8);assert m.mmio[pitch,2]==before and m.get(SHADOW+16*v+4,2)==before
    assert not any(a==pitch for a,_,_ in m.io)
    cases.append(dict(owner=owner,key=key,sequence_close=close,record_pitch_zero=True,shadow_pitch_unchanged_nonzero=True,hardware_pitch_unchanged_nonzero=True,next_Flush_pitch_writes=0))
 report=dict(status='PASS_NEGATIVE_NATIVE_STOP_PITCH_ZERO_ASSUMPTION',cases=cases,case_count=len(cases),executable_sha256=hashlib.sha256(native_flush.EXE.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),conclusion='Native Stop and SeqClose do not zero committed SPU pitch. PITCH0-only quiescence cannot establish ordinary bank-close liveness.',limits=['Original native instructions on synthetic8MiBRAM and register-map SPU, not emulator audio','No cycle, ADPCM decoder, native release-completion or bank-safe certificate','Report contains only hashes/counts/booleans and synthetic fixture identities'])
 (P/'native-stop-pitch-results.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(cases))
if __name__=='__main__':main()
