# SPDX-License-Identifier: MIT
# Adapted self-authored NEW test machine inline for reproducibility; synthetic,
# not a hardware emulator. BIOS/CRC explicitly stubbed in fault-matrix tests.
import unittest,json,zlib,types
from pathlib import Path
import psf_resident_loader as l
# SPDX-License-Identifier: MIT
"""Independent, deliberately small MIPS-I callback test machine.

This is a host-side synthetic model, not an emulator/game execution. Only the
instruction subset needed by the callback is supported. Loads commit after the
following instruction's reads, and every branch/jump executes its delay slot.
"""
import struct


def signed(value, bits=32):
    return (value & ((1 << bits) - 1)) - ((1 << bits) if value & (1 << (bits - 1)) else 0)


class Machine:
    def __init__(self, code, entry, registers=None):
        self.code = dict(code)
        self.pc, self.next_pc = entry, entry + 4
        self.r = list(registers or range(32))
        self.r[0] = 0
        self.memory = {}
        self.pending_load = None
        self.executed = []
        self.writes = []
        self.load_hazards = []
        self.lo = self.hi = 0

    def put(self, address, value, size=4):
        for i in range(size):
            self.memory[(address + i) & 0xffffffff] = (value >> (i * 8)) & 255

    def get(self, address, size=4):
        address &= 0xffffffff
        if address % size:
            raise ValueError('unaligned memory access')
        return sum(self.memory[address + i] << (i * 8) for i in range(size))

    def step(self):
        pc, w = self.pc, self.code[self.pc]
        self.executed.append(pc)
        op, rs, rt, rd, sa, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
        imm = w & 65535
        simm = signed(imm, 16)
        read = set()
        write = {}
        new_load = None
        next_next = (self.next_pc + 4) & 0xffffffff

        def reg(n):
            read.add(n)
            return self.r[n]

        def save(n, value):
            if n:
                write[n] = value & 0xffffffff

        def branch(taken):
            nonlocal next_next
            if taken:
                next_next = (pc + 4 + simm * 4) & 0xffffffff

        if op == 0:
            if fn == 0: save(rd, reg(rt) << sa)
            elif fn == 2: save(rd, reg(rt) >> sa)
            elif fn == 3: save(rd, signed(reg(rt)) >> sa)
            elif fn == 4: save(rd, reg(rt) << (reg(rs) & 31))
            elif fn in (32, 33): save(rd, reg(rs) + reg(rt))
            elif fn in (34, 35): save(rd, reg(rs) - reg(rt))
            elif fn == 36: save(rd, reg(rs) & reg(rt))
            elif fn == 37: save(rd, reg(rs) | reg(rt))
            elif fn == 38: save(rd, reg(rs) ^ reg(rt))
            elif fn == 39: save(rd, ~(reg(rs) | reg(rt)))
            elif fn == 42: save(rd, int(signed(reg(rs)) < signed(reg(rt))))
            elif fn == 43: save(rd, int(reg(rs) < reg(rt)))
            elif fn == 24:
                product = (signed(reg(rs)) * signed(reg(rt))) & 0xffffffffffffffff
                self.lo, self.hi = product & 0xffffffff, product >> 32
            elif fn == 18: save(rd, self.lo)
            elif fn == 16: save(rd, self.hi)
            elif fn == 8: next_next = reg(rs)
            elif fn == 9:
                next_next = reg(rs)
                save(rd, pc + 8)
            else: raise ValueError(f'unsupported SPECIAL {fn}')
        elif op in (2, 3):
            next_next = ((pc + 4) & 0xf0000000) | ((w & 0x3ffffff) << 2)
            if op == 3: save(31, pc + 8)
        elif op == 1:
            if rt == 0: branch(signed(reg(rs)) < 0)
            elif rt == 1: branch(signed(reg(rs)) >= 0)
            else: raise ValueError('unsupported REGIMM')
        elif op == 4: branch(reg(rs) == reg(rt))
        elif op == 5: branch(reg(rs) != reg(rt))
        elif op == 6: branch(signed(reg(rs)) <= 0)
        elif op == 7: branch(signed(reg(rs)) > 0)
        elif op in (8, 9): save(rt, reg(rs) + simm)
        elif op == 10: save(rt, int(signed(reg(rs)) < simm))
        elif op == 11: save(rt, int(reg(rs) < (simm & 0xffffffff)))
        elif op == 12: save(rt, reg(rs) & imm)
        elif op == 13: save(rt, reg(rs) | imm)
        elif op == 14: save(rt, reg(rs) ^ imm)
        elif op == 15: save(rt, imm << 16)
        elif op in (32, 33, 35, 36, 37):
            size = {32: 1, 33: 2, 35: 4, 36: 1, 37: 2}[op]
            value = self.get((reg(rs) + simm) & 0xffffffff, size)
            if op in (32, 33): value = signed(value, size * 8) & 0xffffffff
            new_load = (rt, value)
        elif op in (40, 41, 43):
            size = {40: 1, 41: 2, 43: 4}[op]
            address, value = (reg(rs) + simm) & 0xffffffff, reg(rt)
            self.put(address, value, size)
            self.writes.append((address, size, value & ((1 << (8 * size)) - 1)))
        else: raise ValueError(f'unsupported opcode {op}')
        if self.pending_load:
            n, value = self.pending_load
            if n and n in read: self.load_hazards.append((pc, n))
            if n and n not in write: self.r[n] = value
        for n, value in write.items(): self.r[n] = value
        self.pending_load = new_load
        self.r[0] = 0
        self.pc, self.next_pc = self.next_pc, next_next


def words(blob, address):
    return {address + 4 * i: w[0] for i, w in enumerate(struct.iter_unpack('<I', blob))}



model=types.SimpleNamespace(Machine=Machine)
def run_cases(aux_length=65536, only_success=False, initial_irq=1, strict_cd=True, candidate_dir=None):
    body=bytes((i*17+3)&255 for i in range(2048));aux=bytes((i*13+7)&255 for i in range(aux_length))
    target=l.exe(body,0x80010000,0x80010000)
    c=dict(chunks=[dict(offset=i,size=len(aux[i:i+0x8000]),crc=zlib.crc32(aux[i:i+0x8000])) for i in range(0,len(aux),0x8000)],entry=0x80010000,gp=0,load=0x80010000,size=len(body),header_crc=zlib.crc32(target[:2048]),
           body_crc=zlib.crc32(body),aux_crc=zlib.crc32(aux),aux_size=len(aux),aux_base=0x80200000,
           header_fields=[l.word(target,o) for o in range(0x10,0x38,4)],
           patches=[(0x80010040,l.word(body,0x40),0x12345678),(0x80010044,l.word(body,0x44),0x87654321)],init_entry=0x80200000)
    if candidate_dir is not None:
        root=Path(candidate_dir);c=json.loads((root/'build.json').read_text())['contract'];aux=(root/'FCORE.BIN').read_bytes();aux_length=len(aux)
        target=(Path(__file__).resolve().parent.parent/'private/inputs/ps-f/files/SLPS_017.27').read_bytes();body=target[2048:]
    if candidate_dir is not None and (Path(candidate_dir)/'historical_layout.json').exists():
        g=json.loads((Path(candidate_dir)/'historical_layout.json').read_text());saved=(Path(candidate_dir)/'FBOOT.EXE').read_bytes()
        for row in g['rows']:assert struct.unpack_from('<I',saved,2048+row['pc']-l.word(saved,0x18))[0]==row['word']
        g['exe']=saved
    else:
        g=l.generate(c)
        if candidate_dir is not None:assert g['exe']==(Path(candidate_dir)/'SRWFMOD.EXE').read_bytes()
    rows=g['rows'];results=[]
    for fault in (('none',) if only_success else ('none','missing_aux','short_aux','corrupt_aux','short_body','bad_header','last_preimage','two_mib','copy_corruption','second_corrupt','first_short','init_failure','corrupt_body')):
        class ProbeMachine(model.Machine):
            def canonical(self,address):
                if 0xa0000000<=address<0xa0800000:
                    return 0x80000000+((address-0xa0000000)%(0x200000 if fault=='two_mib' else 0x800000))
                return address
            def put(self,address,value,size=4):return super().put(self.canonical(address),value,size)
            def get(self,address,size=4):return super().get(self.canonical(address),size)
        m=ProbeMachine({r['pc']:r['word'] for r in rows},l.BASE)
        opened=[]
        m.r[29]=0x801fff00;m.r[31]=0x80002000
        initial=list(m.r)
        for i,b in enumerate(g['exe'][2048:]):m.put(l.word(g['exe'],0x18)+i,b,1)
        probes=[(g['labels']['probe_word']|0x20000000)+i*0x200000 for i in range(4)]
        for i,address in enumerate(probes):m.put(address,0x31415926+i)
        probe_before=[m.get(address) for address in probes]
        files={'cdrom:\\SLPS_017.27;1':target,'cdrom:\\FCORE.BIN;1':aux}
        if fault=='missing_aux':del files['cdrom:\\FCORE.BIN;1']
        if fault=='first_short':files['cdrom:\\FCORE.BIN;1']=aux[:32767]
        if fault=='second_corrupt':files['cdrom:\\FCORE.BIN;1']=aux[:32768]+b'X'+aux[32769:]
        if fault=='short_aux':files['cdrom:\\FCORE.BIN;1']=aux[:-1]
        if fault=='corrupt_aux':files['cdrom:\\FCORE.BIN;1']=b'X'+aux[1:]
        if fault=='short_body':files['cdrom:\\SLPS_017.27;1']=target[:-1]
        if fault=='bad_header':files['cdrom:\\SLPS_017.27;1']=b'X'+target[1:]
        if fault=='corrupt_body':files['cdrom:\\SLPS_017.27;1']=target[:2048]+b'X'+target[2049:]
        reads=[];fd={};nfd=3;irq=initial_irq;flush=0;setmem=[];init_calls=0;mutated=False;steps=0
        while m.pc not in (c['entry'],g['labels']['diagnostic_stop']):
            steps+=1;assert steps<400000
            if fault=='copy_corruption' and m.pc==g['labels']['copied_crc_begin'] and not mutated:
                m.put(c['aux_base'],0xbad);mutated=True
            if fault=='last_preimage' and m.pc==g['labels']['preimage_loop'] and not mutated:
                m.put(c['patches'][-1][0],0xbad);mutated=True
            if m.pc == c['init_entry']:
                assert irq==0 and flush==1
                assert not [x for x in m.writes if x[0] in {p[0] for p in c['patches']}]
                init_calls+=1
                ra=m.r[31]
                for r in [1,*range(2,16),24,25]:m.r[r]=0xcafe0000+r
                m.r[2]=0 if fault=='init_failure' else 1
                m.pc=ra;m.next_pc=ra+4
            elif m.pc in (0xa0,0xb0,g['labels']['crc32']):
                assert m.pending_load is None
                ra=m.r[31];args=m.r[4:7];result=0
                if m.pc==g['labels']['crc32']:
                    result=zlib.crc32(bytes(m.get(args[0]+i,1) for i in range(args[1])))
                elif m.pc==0xa0:
                    if m.r[9]==0x44:flush+=1
                    elif m.r[9]==0x9f:
                        assert args[0] in (2,8);setmem.append(args[0])
                    else:raise AssertionError('Unexpected A0 selector')
                else:
                    assert irq==1
                    n=m.r[9]
                    if n==0x32:
                        name='';a=args[0]
                        while m.get(a,1):name+=chr(m.get(a,1));a+=1
                        opened.append(name);result=-1
                        if name in files:result=nfd;fd[nfd]=[name,0];nfd+=1
                    elif n==0x34:
                        assert args[1]+args[2]<=0x80200000, 'BIOS read must stay in low RAM'
                        name,pos=fd[args[0]]
                        reads.append(dict(name=name,offset=pos,bytes=args[2],sector_aligned=pos%2048==args[2]%2048==0))
                        if 'FCORE' in name:assert args[1]==l.STAGING and args[2]<=32768
                        if strict_cd and (pos%2048 or args[2]%2048):result=-1
                        else:
                            chunk=files[name][pos:pos+args[2]]
                            for i,b in enumerate(chunk):m.put(args[1]+i,b,1)
                            fd[args[0]][1]+=len(chunk);result=len(chunk)
                    elif n==0x36:del fd[args[0]]
                    else:raise AssertionError('BIOS selector')
                for r in [1,*range(2,16),24,25]:m.r[r]=0xcafe0000+r
                m.r[2]=result&0xffffffff;m.r[31]=ra;m.pc=ra;m.next_pc=ra+4
            elif m.code[m.pc]==12:
                n=m.r[4]
                if n==1:m.r[2]=irq;irq=0
                elif n==2:irq=1
                else:raise AssertionError('syscall')
                m.pc=m.next_pc;m.next_pc+=4
            else:
                if m.pc==g['labels']['probe_write_first']:assert setmem==[8]
                m.step()
        stores=[x for x in m.writes if x[0] in {p[0] for p in c['patches']}]
        success=fault=='none' and (not strict_cd or aux_length%2048==0)
        assert len(stores)==(len(c['patches']) if success else 0)
        assert not m.load_hazards and not fd
        assert all(m.get(x['pc'])==x['word'] for x in rows if x['pc']!=g['labels']['probe_word']), 'Header/staging cannot overwrite code/data'
        assert [m.get(address) for address in probes]==probe_before
        if fault=='two_mib':assert not any('FCORE' in n for n in opened)
        entered=m.pc==c['entry']
        assert entered==(fault not in ('short_body','bad_header','corrupt_body','last_preimage'))
        if entered:
            assert irq==initial_irq
            assert all(m.r[l.R[r]]==initial[l.R[r]] for r in l.PRESERVE+['sp'])
        assert init_calls==(1 if success or fault=='init_failure' else 0)
        if entered:assert setmem==([8] if success else [8,2])
        if success:assert flush==2 and all(m.get(p[0])==p[2] for p in c['patches'])
        results.append(dict(fault=fault,target_entered=entered,patch_stores=len(stores),flushes=flush,probe_words_restored=True,aux_opened=any('FCORE' in n for n in opened),reads=reads))
    return dict(aux_length=aux_length,schema='resident-chunk-loader-focused-v1',status='PASS',cases=results,runtime_validated=False,crc_stubbed=True,bios_high_ram_reads=0)

class LoaderTests(unittest.TestCase):
 def test_v001_nonsector_read_reproduces_fallback(self):
  p=Path(__file__).resolve().parent.parent/'private/silent_v001/resident'
  if not p.exists():self.skipTest('private historical artifact absent')
  r=run_cases(only_success=True,candidate_dir=p);self.assertEqual(r['cases'][0]['patch_stores'],0);self.assertTrue(r['cases'][0]['target_entered'])
 def test_sector_padded_payload_publishes(self):
  r=run_cases(45056,True);self.assertEqual(r['cases'][0]['patch_stores'],2)
 def test_fault_matrix(self):self.assertEqual(run_cases()['status'],'PASS')
 def test_disabled_entry(self):self.assertEqual(run_cases(initial_irq=0)['status'],'PASS')
 def test_128k_four_chunks(self):self.assertEqual(run_cases(131072,True)['status'],'PASS')
 def test_actual_emitted_crc(self):
  target=l.exe(bytes(2048),0x80010000,0x80010000)
  c=dict(chunks=[dict(offset=0,size=2048,crc=0)],aux_size=2048,aux_base=0x80200000,load=0x80010000,size=2048,header_crc=0,body_crc=0,aux_crc=0,header_fields=[l.word(target,o)for o in range(0x10,0x38,4)],patches=[(0x80010000,0,0)],entry=0x80010000,init_entry=None)
  g=l.generate(c)
  for length in (0,1,15,16,257,2048):
   data=bytes((i*73+31)&255 for i in range(length));m=Machine({r['pc']:r['word']for r in g['rows']},g['labels']['crc32'])
   for r in g['rows']:m.put(r['pc'],r['word'])
   for i,b in enumerate(data):m.put(0x80020000+i,b,1)
   m.r[4]=0x80020000;m.r[5]=length;m.r[31]=0x80001000;steps=0
   while m.pc!=0x80001000:
    m.step();steps+=1;self.assertLess(steps,100000)
   self.assertEqual(m.r[2],zlib.crc32(data));self.assertFalse(m.load_hazards)
 def test_unknown_target(self):
  with self.assertRaises(ValueError):l.make_contract(b'bad',bytes(4),[],init_entry=0x80200000,code_ranges=[(0x80200000,0x80200004)])
 def test_real_original_contract(self):
  p=Path(__file__).resolve().parent.parent/'private/inputs/ps-f/files/SLPS_017.27'
  if not p.exists():self.skipTest('private original absent')
  target=p.read_bytes();aux=bytes(2048)
  c=l.make_contract(target,aux,[],init_entry=0x80200000,code_ranges=[(0x80200000,0x80200008)],zero_ranges=[(0x80200008,0x80200010)])
  self.assertEqual(c['patches'],[(0x800671b0,0x24040002,0x24040008)])
  self.assertEqual(c['header_fields'][8],0x801ffff0)
  g=l.generate(c);self.assertLessEqual(g['code_data_bytes'],4096)
  self.assertEqual(g['helper_name'],'FCORE.BIN;1');self.assertEqual(g['wrapper_name'],'SRWFMOD.EXE;1')
  self.assertEqual(l.sha(target),l.ORIGINAL_SHA)
  with self.assertRaises(ValueError):l.make_contract(target,bytes(131076),[],init_entry=0x80200000,code_ranges=[(0x80200000,0x80200004)])
  with self.assertRaises(ValueError):l.make_contract(target,b'X'*16,[],init_entry=0x80200000,code_ranges=[(0x80200000,0x80200008)],zero_ranges=[(0x80200008,0x80200010)])
if __name__=='__main__':unittest.main()
