# SPDX-License-Identifier: MIT
"""F-specific counted-chunk/index-block bootstrap candidate. Explicit repacked-stop policy;
synthetic control tests only, no media or game readiness claim.
Only emits private candidate bytes; never patches an original file. Authentic
F target stays SetMem2 on failure; SetMem8 delay argument is published alongside
all hooks ONLY after probe, payload validation, cache flush and successful init.
Synthetic model tests are not BIOS/gameplay evidence.
"""
import hashlib
import re
import struct
import zlib

ORIGINAL_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
WRAPPER_NAME, TARGET_NAME, HELPER_NAME = 'SRWFMOD.EXE;1', 'SLPS_017.27;1', 'FCORE.BIN;1'
STAGING, BASE, SCRATCH = 0x801e0000, 0x801e8000, 0x801e0000
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
R={r:i for i,r in enumerate(REG)}
PRESERVE=['ra','gp','a0','a1']+[f's{i}' for i in range(8)]+['fp']
FRAME=80

def need(ok, why):
    if not ok: raise ValueError(why)

def sha(b): return hashlib.sha256(b).hexdigest()
def word(b,o): return struct.unpack_from('<I',b,o)[0]

class Asm:
    def __init__(self,base): self.base=base; self.rows=[]; self.labels={}; self.fix=[]
    @property
    def pc(self): return self.base+len(self.rows)*4
    def label(self,s): need(s not in self.labels,'Duplicate label'); self.labels[s]=self.pc
    def emit(self,w,s): self.rows.append(dict(pc=self.pc,word=w,asm=s))
    def nop(self): self.emit(0,'nop')
    def i(self,op,t,s,n,name): self.emit(op<<26|R[s]<<21|R[t]<<16|(n&65535),f'{name} {t},{s},{n}')
    def rr(self,fn,d,s,t,name): self.emit(R[s]<<21|R[t]<<16|R[d]<<11|fn,f'{name} {d},{s},{t}')
    def shift(self,fn,d,t,n): self.emit(R[t]<<16|R[d]<<11|n<<6|fn,f'shift{fn} {d},{t},{n}')
    def li(self,t,n):
        if -32768<=n<=32767:self.i(9,t,'zero',n,'addiu')
        else:self.i(15,t,'zero',n>>16,'lui');self.i(13,t,t,n&65535,'ori')
    def addr(self,t,l):
        self.fix.append((len(self.rows),l,'hi'));self.i(15,t,'zero',0,'lui')
        self.fix.append((len(self.rows),l,'lo'));self.i(13,t,t,0,'ori')
    def mov(self,d,s): self.rr(33,d,s,'zero','addu')
    def add(self,d,s,n): self.i(9,d,s,n,'addiu')
    def load(self,d,o,s,width=4): self.i({1:36,4:35}[width],d,s,o,'load');self.nop()
    def sw(self,t,o,s): self.i(43,t,s,o,'sw')
    def b(self,op,s,t,l): self.fix.append((len(self.rows),l,'branch'));self.emit(op<<26|R[s]<<21|R[t]<<16,f'b{op} {s},{t},{l}');self.nop()
    def jump(self,t,link=False):
        if isinstance(t,str):self.fix.append((len(self.rows),t,'jump'));v=0
        else:need((self.pc+4)&0xf0000000==t&0xf0000000 and t%4==0,'Jump region');v=t
        self.emit((3 if link else 2)<<26|((v>>2)&0x3ffffff),f'{"jal" if link else "j"} {t}');self.nop()
    def jr(self,r): self.emit(R[r]<<21|8,'jr '+r);self.nop()
    def call(self,t): self.jump(t,True)
    def ck(self,r,n,fail): self.li('t7',n);self.b(5,r,'t7',fail)
    def negative(self,r,fail): self.shift(2,'t7',r,31);self.b(5,'t7','zero',fail)
    def sys(self,n): self.li('a0',n);self.emit(12,'syscall');self.nop()
    def data(self,label,data):
        self.label(label)
        for (w,) in struct.iter_unpack('<I',data.ljust((len(data)+3)//4*4,b'\0')):self.emit(w,'data')
    def finish(self):
        for i,l,k in self.fix:
            row=self.rows[i];v=self.labels[l]
            if k=='branch':v=(v-row['pc']-4)//4;need(-32768<=v<=32767,'Branch range')
            if k=='hi':v>>=16
            if k=='jump':v=(v>>2)&0x3ffffff
            row['word']|=v&(0x3ffffff if k=='jump' else 65535)
        return b''.join(struct.pack('<I',r['word'])for r in self.rows)

def exe(body,base,entry,stack=0x801fff00):
    need(len(body)%2048==0 and base%4==0,'EXE aligned geometry')
    h=bytearray(2048);h[:8]=b'PS-X EXE'
    struct.pack_into('<IIII',h,0x10,entry,0,base,len(body));struct.pack_into('<I',h,0x30,stack)
    return bytes(h)+body

def _scalar_contract(target, aux, patches, *, init_entry, code_ranges, zero_ranges=()):
    need(sha(target)==ORIGINAL_SHA,'Exact original F executable SHA')
    need(target[:8]==b'PS-X EXE','EXE header')
    entry,gp,load,size=struct.unpack_from('<IIII',target,0x10)
    fields=[word(target,o) for o in range(0x10,0x38,4)]
    need((entry,gp,load,size)==(0x800530e4,0,0x80010000,0x135800),'F load geometry')
    need(len(target)==size+2048 and load+size<=STAGING,'Target/staging nonalias')
    need(fields[4:8]==[0,0,0,0] and fields[8:]==[0x801ffff0,0],'F BSS/stack header')
    need(0<len(aux)<=0x400000 and len(aux)%2048==0,'Sector-aligned highRAM image <=4MiB')
    spans=[]
    for kind,ranges in [('code',code_ranges),('zero',zero_ranges)]:
        for lo,hi in ranges:
            need(0x80200000<=lo<hi<=0x80200000+len(aux) and lo%4==hi%4==0,'Explicit image ownership')
            if kind=='zero':need(not any(aux[lo-0x80200000:hi-0x80200000]),'BSS bytes must be present and zero')
            spans.append((lo,hi))
    spans.sort();need(all(a[1]<=b[0]for a,b in zip(spans,spans[1:])),'Code/BSS nonalias')
    need(any(lo<=init_entry<hi for lo,hi in code_ranges) and init_entry%4==0,'Init in code')
    out=list(patches);setmem=(0x800671b0,0x24040002,0x24040008)
    need(all(x[0]!=setmem[0] for x in out),'SetMem patch automatically owned')
    out.append(setmem)
    need(1<=len(out)<=40 and len({x[0]for x in out})==len(out),'Unique bounded hooks')
    for address,before,new in out:
        need(address%4==0 and load<=address<=load+size-4 and 0<=new<=0xffffffff,'Hook bounds')
        need(word(target,2048+address-load)==before,'All original preimages')
    chunks=[dict(offset=i,size=len(aux[i:i+0x8000]),crc=zlib.crc32(aux[i:i+0x8000]))for i in range(0,len(aux),0x8000)]
    return dict(entry=entry,gp=gp,load=load,size=size,header_fields=fields,header_crc=zlib.crc32(target[:2048]),body_crc=zlib.crc32(target[2048:]),target_sha256=sha(target),aux_sha256=sha(aux),aux_crc=zlib.crc32(aux),aux_size=len(aux),aux_base=0x80200000,reserved_end=0x80200000+len(aux),chunks=chunks,patches=out,init_entry=init_entry,code_ranges=list(code_ranges),zero_ranges=list(zero_ranges),ownership=dict(staging=[STAGING,BASE],wrapper=[BASE,BASE+4096],image=[0x80200000,0x80200000+len(aux)]))

INDEX_DESTINATION=0x8010ffcc
INDEX_BYTES=640

def _index_table(table,archive_size):
    need(type(archive_size)is int and INDEX_BYTES<=archive_size<=0xffffffff,'32-bit archive size')
    need(len(table)==INDEX_BYTES and word(table,0)==INDEX_BYTES,'Fixed80-pair index geometry')
    previous=INDEX_BYTES
    for i in range(80):
        start=i*8+word(table,i*8);end=i*8+4+word(table,i*8+4)
        need(previous<=start<end<=archive_size and start%4==end%4==0 and end-start>=8,'Repacked index bounds/order')
        previous=end
    need(previous==archive_size,'Exact repacked archive end')

def _index_block(c):
    block=c.get('index_block')
    policy=c.get('archive_policy','preserved-native')
    need(policy in ('preserved-native','repacked-stop'),'Explicit known archive policy')
    if block is None:
        need(policy=='preserved-native','Repacked policy requires authenticated index block')
        return None
    need(policy=='repacked-stop','Index relocation requires explicit stop-on-failure policy')
    need(block['destination']==INDEX_DESTINATION and block['size']==INDEX_BYTES,'Only exact F embedded index span')
    source=block['source'];need(type(source)is int and source%4==0 and c['aux_base']<=source and source+INDEX_BYTES<=c['aux_base']+c['aux_size'],'Index source in authenticated resident')
    before=bytes.fromhex(block['before_hex']);need(len(before)==INDEX_BYTES and sha(before)==block['before_sha256'],'Complete original index preimage')
    need(0<=block['after_crc32']<=0xffffffff,'Replacement index CRC')
    need(not any(INDEX_DESTINATION<=p[0]<INDEX_DESTINATION+INDEX_BYTES for p in c['patches']),'Scalar/index destination conflict')
    need(all(source+INDEX_BYTES<=lo or hi<=source for lo,hi in c.get('code_ranges',[])+c.get('zero_ranges',[])),'Index data cannot alias code/BSS')
    return block

def make_contract(target,aux,patches,*,init_entry,code_ranges,zero_ranges=(),index_source=None,index_archive_size=None,archive_policy=None):
    c=_scalar_contract(target,aux,patches,init_entry=init_entry,code_ranges=code_ranges,zero_ranges=zero_ranges)
    if index_source is not None:
        need(archive_policy=='repacked-stop','Explicit approved repacked-stop package policy required')
        c['archive_policy']='repacked-stop'
        need(type(index_source)is int and index_source%4==0 and c['aux_base']<=index_source and index_source+INDEX_BYTES<=c['reserved_end'],'Replacement table address')
        need(type(index_archive_size)is int and index_archive_size>=INDEX_BYTES,'Explicit repacked archive size')
        off=index_source-c['aux_base'];after=aux[off:off+INDEX_BYTES];_index_table(after,index_archive_size)
        before=target[2048+INDEX_DESTINATION-c['load']:2048+INDEX_DESTINATION-c['load']+INDEX_BYTES]
        c['index_block']=dict(destination=INDEX_DESTINATION,source=index_source,size=INDEX_BYTES,before_hex=before.hex(),before_sha256=sha(before),after_crc32=zlib.crc32(after),after_sha256=sha(after),new_archive_size=index_archive_size)
        _index_block(c)
    else:
        need(index_archive_size is None,'Archive size without index source')
        need(archive_policy in (None,'preserved-native'),'Repacked policy without index block')
    return c

def generate(c, target_name=TARGET_NAME, guard_mode='full'):
    need(guard_mode == 'full', 'Full original-body CRC required')
    need(isinstance(target_name,str) and re.fullmatch(r'[A-Z0-9_]{1,8}\.[A-Z0-9_]{1,3};1',target_name) is not None, 'Target name must be uppercase ASCII root ISO8.3 with version ;1, without a path')
    need(target_name == TARGET_NAME, 'Exact F target name')
    extents=None
    block=_index_block(c)
    chunks=c['chunks']
    need(1<=len(chunks)<=128 and sum(x['size'] for x in chunks)==c['aux_size'],'Bounded chunk total')
    need(isinstance(c['aux_size'],int) and 0<c['aux_size']<=0x400000 and c['aux_size']%2048==0,'Explicit 4MiB aligned payload cap')
    need(c.get('reserved_end',c['aux_base']+c['aux_size'])==c['aux_base']+c['aux_size'],'Exact reserved image end')
    offset=0
    for x in chunks:
        need(x['offset']==offset and x['size']==min(0x8000,c['aux_size']-offset) and 0<x['size']<=0x8000 and x['size']%2048==0 and x['offset']%2048==0 and 0<=x['crc']<=0xffffffff,'Contiguous aligned chunk')
        offset+=x['size']
    need(c['aux_base']==0x80200000 and offset<=0x400000,'Core file bound')
    a=Asm(BASE);a.label('entry');a.add('sp','sp',-FRAME)
    for i,r in enumerate(PRESERVE):a.sw(r,16+4*i,'sp')
    # Existing BIOS syscall API. Remember canonical entry critical-state.
    a.sys(1);a.sw('v0',68,'sp');a.sys(2)
    a.addr('a0','target_name');a.li('a1',1);a.call('open');a.mov('s0','v0');a.negative('v0','target_stop')
    a.mov('a0','s0');a.li('a1',SCRATCH);a.li('a2',2048);a.call('read');a.ck('v0',2048,'target_close_stop')
    a.label('header_validate');a.li('s1',SCRATCH+0x10);a.addr('s2','header_fields');a.li('s3',10)
    a.label('field_loop');a.load('t0',0,'s1');a.load('t1',0,'s2');a.b(5,'t0','t1','target_close_stop')
    a.add('s1','s1',4);a.add('s2','s2',4);a.add('s3','s3',-1);a.b(5,'s3','zero','field_loop')
    a.label('header_crc_begin');a.li('a0',SCRATCH);a.li('a1',2048);a.call('crc32');a.label('header_crc_end');a.ck('v0',c['header_crc'],'target_close_stop')
    a.label('target_body_read');a.mov('a0','s0');a.li('a1',c['load']);a.li('a2',c['size']);a.call('read');a.mov('s1','v0')
    a.mov('a0','s0');a.call('close');a.negative('v0','target_stop');a.ck('s1',c['size'],'target_stop')
    if guard_mode=='full':
        a.label('body_crc_begin');a.li('a0',c['load']);a.li('a1',c['size']);a.call('crc32');a.label('body_crc_end');a.ck('v0',c['body_crc'],'target_stop')
    if guard_mode=='reduced':
        # Target instructions must be admitted independently of helper I/O.
        a.label('target_preimage_begin');a.sys(1);a.addr('s1','patches');a.li('s2',len(c['patches']))
        a.label('target_preimage_loop');a.load('t0',0,'s1');a.load('t1',4,'s1');a.load('t2',0,'t0');a.b(5,'t1','t2','target_stop')
        a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','target_preimage_loop')
        a.label('target_preimage_verified');a.sys(2)
    a.label('target_valid')
    # BIOS A0/9F: explicitly enable 8MiB before probing; original boot selected2MiB.
    # A successful call is NOT proof: the following reversible alias probe gates helper I/O.
    a.label('setmem8_begin');a.li('a0',8);a.call('setmem');a.label('setmem8_done')
    # Probe a word explicitly owned by this wrapper at four 2MiB bank offsets.
    # BIOS loading has completed and no resident I/O is active. IRQ exclusion is
    # not a DMA-stop claim. DuckStation documented 2MiB/8MiB modes only.
    a.sys(1);a.addr('t0','probe_word');a.li('t1',0x20000000);a.rr(37,'t0','t0','t1','or')
    a.li('t7',0x200000)
    for dst,src in [('t1','t0'),('t2','t1'),('t3','t2')]:a.rr(33,dst,src,'t7','addu')
    for saved,address in zip(['s4','s5','s6','s7'],['t0','t1','t2','t3']):a.load(saved,0,address)
    for register,value in zip(['t4','t5','t6','t7'],[0x13579bdf,0x2468ace0,0x5aa55aa5,0xa55aa55a]):a.li(register,value)
    a.label('probe_write_first')
    for value,address in zip(['t4','t5','t6','t7'],['t0','t1','t2','t3']):a.sw(value,0,address)
    for value,address in zip(['t4','t5','t6','t7'],['t0','t1','t2','t3']):a.load('v0',0,address);a.b(5,'v0',value,'probe_fail')
    for value,address in zip(['t7','t6','t5','t4'],['t0','t1','t2','t3']):a.sw(value,0,address)
    for value,address in zip(['t7','t6','t5','t4'],['t0','t1','t2','t3']):a.load('v0',0,address);a.b(5,'v0',value,'probe_fail')
    a.label('probe_restore_success')
    for saved,address in zip(['s7','s6','s5','s4'],['t3','t2','t1','t0']):a.sw(saved,0,address)
    a.sys(2);a.jump('capability_verified')
    a.label('probe_fail')
    for saved,address in zip(['s7','s6','s5','s4'],['t3','t2','t1','t0']):a.sw(saved,0,address)
    a.jump('fallback')
    a.label('capability_verified');a.addr('a0','aux_name');a.li('a1',1);a.call('open');a.mov('s0','v0');a.negative('v0','fallback')
    # Canonical full32KiB chunks, last partial sector chunk. Keep source CRC
    # table in owned wrapper; counted loop avoids per-chunk code expansion.
    a.addr('s4','chunk_crcs');a.li('s5',c['aux_size']);a.li('s6',c['aux_base'])
    a.label('chunk_loop');a.li('s7',0x8000);a.rr(43,'t0','s5','s7','sltu')
    a.b(4,'t0','zero','chunk_size_ready');a.mov('s7','s5')
    a.label('chunk_size_ready');a.load('fp',0,'s4')
    a.mov('a0','s0');a.li('a1',STAGING);a.mov('a2','s7');a.call('read')
    a.b(5,'v0','s7','aux_close_fallback')
    a.label('chunk_crc_begin');a.li('a0',STAGING);a.mov('a1','s7');a.call('crc32')
    a.label('chunk_crc_end');a.b(5,'v0','fp','aux_close_fallback')
    a.sys(1);a.li('s1',STAGING);a.mov('s2','s6');a.shift(2,'s3','s7',2)
    a.label('copy_loop');a.load('t0',0,'s1');a.sw('t0',0,'s2')
    a.add('s1','s1',4);a.add('s2','s2',4);a.add('s3','s3',-1);a.b(5,'s3','zero','copy_loop')
    a.label('copy_done');a.sys(2)
    a.rr(33,'s6','s6','s7','addu');a.rr(35,'s5','s5','s7','subu');a.add('s4','s4',4)
    a.b(5,'s5','zero','chunk_loop')
    a.mov('a0','s0');a.call('close');a.negative('v0','fallback');a.sys(1)
    if extents:
        a.label('copied_crc_begin')
        for index,extent in enumerate(extents):
            a.label(f'copied_extent{index}_crc_begin');a.li('a0',extent['destination']);a.li('a1',extent['size']);a.call('crc32')
            a.label(f'copied_extent{index}_crc_end');a.ck('v0',extent['crc32'],'fallback')
        a.label('copied_crc_end')
    else:
        a.label('copied_crc_begin');a.li('a0',c['aux_base']);a.li('a1',c['aux_size']);a.call('crc32');a.label('copied_crc_end');a.ck('v0',c['aux_crc'],'fallback')
    # No consumer may run until every preimage passed and state is initialized.
    a.sys(1);a.addr('s1','patches');a.li('s2',len(c['patches']))
    a.label('preimage_loop');a.load('t0',0,'s1');a.load('t1',4,'s1');a.load('t2',0,'t0');a.b(5,'t1','t2','target_stop')
    a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','preimage_loop')
    def check_index(prefix):
        a.li('s1',INDEX_DESTINATION);a.addr('s2','index_before');a.li('s3',INDEX_BYTES//4)
        a.label(prefix+'_index_loop');a.load('t0',0,'s1');a.load('t1',0,'s2');a.b(5,'t0','t1','target_stop')
        a.add('s1','s1',4);a.add('s2','s2',4);a.add('s3','s3',-1);a.b(5,'s3','zero',prefix+'_index_loop')
    if block:check_index('pre_init')
    # Core code arrived via staging and CPU copy: flush BEFORE first execution.
    a.label('preimage_verified');a.label('pre_init_flush');a.call('flush');a.label('state_init')
    if c['init_entry'] is not None:
        a.call(c['init_entry'])
        if block:a.mov('s7','v0')
        else:a.ck('v0',1,'fallback')
    elif block:a.li('s7',1)
    a.label('state_init_done')
    if block:
        # Init may change resident BSS but must not corrupt original index or
        # scalar hook preimages. Recheck even on init failure before fallback.
        check_index('post_init')
        a.addr('s1','patches');a.li('s2',len(c['patches']));a.label('post_init_scalar_loop')
        a.load('t0',0,'s1');a.load('t1',4,'s1');a.load('t2',0,'t0');a.b(5,'t1','t2','target_stop')
        a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','post_init_scalar_loop')
        a.ck('s7',1,'fallback')
        a.label('index_source_crc_begin');a.li('a0',block['source']);a.li('a1',INDEX_BYTES);a.call('crc32')
        a.label('index_source_crc_end');a.ck('v0',block['after_crc32'],'fallback')
        # Commit interval: IRQ excluded; no calls, error branches or external
        # consumer execution until all160index words AND scalar hooks stored.
        a.label('publication_begin');a.li('s1',block['source']);a.li('s2',INDEX_DESTINATION);a.li('s3',INDEX_BYTES//4)
        a.label('index_publish_loop');a.load('t0',0,'s1');a.sw('t0',0,'s2')
        a.add('s1','s1',4);a.add('s2','s2',4);a.add('s3','s3',-1);a.b(5,'s3','zero','index_publish_loop')
    a.addr('s1','patches');a.li('s2',len(c['patches']));a.label('publish')
    a.load('t0',0,'s1');a.load('t1',8,'s1');a.sw('t1',0,'t0');a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','publish')
    a.label('publication_done');a.jump('handoff');a.label('fallback')
    if block:
        # Repacked archive cannot be consumed with the original unpatched index.
        # User-approved minimal stop, not a native fallback or recovery UI.
        a.jump('target_stop')
    else:a.sys(1);a.li('a0',2);a.call('setmem')
    a.label('handoff');a.call('flush');a.load('t0',68,'sp');a.b(4,'t0','zero','restore');a.sys(2)
    a.label('restore')
    for i,r in enumerate(PRESERVE):a.load(r,16+4*i,'sp')
    a.add('sp','sp',FRAME);a.label('handoff_jump');a.jump(c['entry'])
    a.label('aux_close_fallback');a.mov('a0','s0');a.call('close');a.jump('fallback')
    a.label('target_close_stop');a.mov('a0','s0');a.call('close')
    a.label('target_stop');a.sys(1);a.label('diagnostic_stop');a.jump('diagnostic_stop')
    for name,selector in [('open',0x32),('read',0x34),('close',0x36)]:
        a.label(name);a.li('t2',0xb0);a.jr('t2')
        # Replace harmless jr delay with required BIOS selector.
        a.rows[-1]['word']=9<<26|R['t1']<<16|selector;a.rows[-1]['asm']=f'addiu t1,zero,{selector}'
    a.label('setmem');a.li('t2',0xa0);a.jr('t2');a.rows[-1]['word']=9<<26|R['t1']<<16|0x9f;a.rows[-1]['asm']='addiu t1,zero,159'
    a.label('flush');a.li('t2',0xa0);a.jr('t2');a.rows[-1]['word']=9<<26|R['t1']<<16|0x44;a.rows[-1]['asm']='addiu t1,zero,68'
    # Reflected CRC32: two nibble-table updates per byte, same init/final XOR.
    table=[]
    for n in range(16):
        v=n
        for _ in range(4):v=(v>>1)^(0xedb88320 if v&1 else 0)
        table.append(v)
    a.label('crc32');a.li('v0',-1);a.addr('t4','crc_table')
    a.b(4,'a1','zero','crc_done');a.label('crc_byte')
    a.load('t0',0,'a0',1);a.rr(38,'v0','v0','t0','xor')
    for _ in range(2):
        a.i(12,'t2','v0',15,'andi');a.shift(0,'t2','t2',2)
        a.rr(33,'t2','t4','t2','addu');a.load('t2',0,'t2')
        a.shift(2,'v0','v0',4);a.rr(38,'v0','v0','t2','xor')
    a.add('a0','a0',1);a.add('a1','a1',-1);a.b(5,'a1','zero','crc_byte')
    a.label('crc_done');a.li('t0',-1);a.rr(38,'v0','v0','t0','xor');a.jr('ra')
    a.data('crc_table',struct.pack('<16I',*table))
    if block:a.data('index_before',bytes.fromhex(block['before_hex']))
    a.data('chunk_crcs',struct.pack('<'+str(len(chunks))+'I',*[x['crc']for x in chunks]))
    a.label('code_end');a.data('target_name',b'cdrom:\\'+target_name.encode('ascii')+b'\0');a.data('aux_name',b'cdrom:\\'+HELPER_NAME.encode('ascii')+b'\0')
    a.data('header_fields',struct.pack('<10I',*c['header_fields']));a.data('patches',b''.join(struct.pack('<III',*p)for p in c['patches']));a.data('probe_word',bytes(4))
    body=a.finish();need(len(body)<=4096,f'Wrapper code/data exceeds owned 4096B: {len(body)}')
    if guard_mode=='reduced':a.labels['publication_store']=a.labels['publish']+16
    stages={name:dict(begin=a.labels[name+'_crc_begin'],end=a.labels[name+'_crc_end'],bytes=size,crc_function_instructions=21*size+9)for name,size in [('header',2048),('body',c['size']),('copied',c['aux_size'])]}
    if block:stages['index_source']=dict(begin=a.labels['index_source_crc_begin'],end=a.labels['index_source_crc_end'],bytes=INDEX_BYTES,crc_function_instructions=21*INDEX_BYTES+9)
    stages['chunks']=dict(begin=a.labels['chunk_crc_begin'],end=a.labels['chunk_crc_end'],bytes=c['aux_size'],iterations=len(chunks),crc_function_instructions=21*c['aux_size']+9*len(chunks))
    return dict(exe=exe(bytes(BASE-STAGING)+body.ljust(4096,b'\0'),STAGING,BASE,stack=c['header_fields'][8]),rows=a.rows,labels=a.labels,contract=c,code_data_bytes=len(body),frame=FRAME,stages=stages,target_name=target_name,guard_mode=guard_mode,runtime_body_crc=guard_mode=='full',wrapper_name=WRAPPER_NAME,helper_name=HELPER_NAME)

