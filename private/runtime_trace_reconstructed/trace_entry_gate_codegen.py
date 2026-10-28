"""Local diagnostic prototype; not installed. No hardware timer/MMIO reads.
Requires authenticated original + accepted resident contract before media use.
"""
import sys,struct,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from psf_resident_loader import Asm,R,ORIGINAL_SHA
BASE=0x8020b000; META=0x8020b3c0; BUFFER=0x8020b400; LIMIT=128
BUSY=0x801501ec; DISPATCH=0x8012eba4

def generate(branch_word, delay_word, chain):
    # Explicit original preimage arguments: caller must authenticate before use.
    assert branch_word>>26 in (4,5)
    off=branch_word&65535;off=off-65536 if off&32768 else off
    assert 0x800fa9b0+off*4==0x800fabb8
    assert delay_word>>26==43 # displaced native register-save delay slot
    assert 0x80200000<=chain<BASE and chain%4==0
    a=Asm(BASE)
    def prologue(site):
        a.add('sp','sp',-176);a.sw('t0',0,'sp');a.sw('t1',4,'sp')
        a.mov('t0','sp');a.li('t1',-8);a.rr(36,'sp','sp','t1','and')
        a.sw('t0',168,'sp');a.li('t1',site);a.sw('t1',164,'sp');a.jump('save')
    a.label('busy_entry');prologue(1)
    a.label('tail_entry');prologue(5)
    a.label('save')
    kept=[n for n in range(1,32) if n not in (8,9,29)]
    names={v:k for k,v in R.items()}
    for i,n in enumerate(kept):a.sw(names[n],16+4*i,'sp')
    a.li('t0',META);a.load('t1',0,'t0');a.li('t2',LIMIT)
    a.b(4,'t1','t2','restore') # stop full, never overwrite/increment
    a.load('t2',4,'t0');a.b(5,'t2','zero','capture')
    a.load('t2',164,'sp');a.li('t3',1);a.b(5,'t2','t3','restore') # only busy-check entry can arm
    a.li('t2',BUSY);a.load('t2',0,'t2');a.li('t3',1)
    a.b(5,'t2','t3','restore');a.sw('t3',4,'t0')
    a.label('capture')
    a.shift(0,'t2','t1',4);a.li('t3',BUFFER);a.rr(33,'t2','t2','t3','addu')
    a.load('t3',164,'sp');a.sw('t3',0,'t2')
    a.li('t3',BUSY);a.load('t3',0,'t3');a.sw('t3',4,'t2')
    a.li('t3',DISPATCH);a.load('t3',0,'t3');a.sw('t3',8,'t2')
    a.emit(0x40000000|(R['t3']<<16)|(12<<11),'mfc0 t3,SR');a.nop();a.sw('t3',12,'t2')
    a.add('t1','t1',1);a.sw('t1',0,'t0')
    a.label('restore')
    # Select return path before restoring temporary registers.
    a.load('t0',164,'sp');a.li('t1',1);a.b(4,'t0','t1','restore_busy')
    def epilogue():
        for i,n in enumerate(kept):a.load(names[n],16+4*i,'sp')
        a.load('t0',168,'sp');a.mov('sp','t0')
        a.load('t0',0,'sp');a.load('t1',4,'sp');a.add('sp','sp',176)
    epilogue();a.jump(chain)
    a.label('restore_busy');epilogue()
    # Re-encode only branch displacement, replay original delay word exactly.
    a.fix.append((len(a.rows),'busy_taken','branch'))
    a.emit(branch_word&0xffff0000,'original busy branch (relocated)');a.emit(delay_word,'original delay-slot register save')
    a.jump(0x800fa9b4)
    a.label('busy_taken');a.jump(0x800fabb8)
    blob=a.finish();assert len(blob)<=META-BASE,(len(blob),META-BASE)
    image=blob.ljust(4096,b'\0')
    return image,a

def checked_generate(original,accepted,build):
    assert hashlib.sha256(original).hexdigest()==ORIGINAL_SHA,'original identity'
    assert len(accepted)==0xb000,'accepted resident length'
    c=build['contract'];assert hashlib.sha256(accepted).hexdigest()==c['aux_sha256']
    word=lambda addr:struct.unpack_from('<I',original,addr-0x80010000+0x800)[0]
    chain=build['symbols']['srwf_native_tick_tail']
    assert any(p[0]==0x800fabb0 and p[2]==0x08000000|((chain>>2)&0x3ffffff) for p in c['patches'])
    assert word(0x800fabb0)==0x3c018015 and word(0x800fabb4)==0xac2001ec
    return generate(word(0x800fa9ac),word(0x800fa9b0),chain)
