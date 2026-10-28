"""Execute new layer clock/native adapter with original PS1 allocator/Flush.
Private prerequisite ELF/tool inputs only; fake MMIO, no media output or deployment.
See docs/LAYER_NATIVE_ADAPTER.md for the existing-compiler build commands.
"""
import sys,contextlib,io,json,struct
from pathlib import Path
from mips_unaligned_words import merge
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'tools'))
with contextlib.redirect_stdout(io.StringIO()):import verify_psf_reverb_contract as env
k=env.k;m=env.m
p=P/'private/layer_adapter_probe';elf=(p/'probe.elf').read_bytes();sy={line.split()[2]:int(line.split()[0],16)for line in (p/'symbols.txt').read_text().splitlines()if len(line.split())==3}
phoff=struct.unpack_from('<I',elf,28)[0];phsize,phcount=struct.unpack_from('<HH',elf,42)
for i in range(phcount):
 typ,off,va,pa,filesz,memsz,flags,align=struct.unpack_from('<8I',elf,phoff+i*phsize)
 if typ!=1:continue
 loc=va&0x1fffffff;m.mem[loc:loc+memsz]=elf[off:off+filesz]+bytes(memsz-filesz)
 if flags&1:
  for j in range(0,filesz-3,4):m.code[va+j]=struct.unpack_from('<I',elf,off+j)[0]
def execute(entry,args):
 m.pc=entry;m.next_pc=entry+4;m.r[29]=0x801ff000;m.r[31]=k.a.RETURN;m.pending_load=None
 for i,v in enumerate(args):
  if i<4:m.r[4+i]=v
  else:m.put(m.r[29]+16+4*(i-4),v)
 n=0
 while m.pc!=k.a.RETURN:
  n+=1
  if n>1000000:raise AssertionError('probe instruction bound')
  try:
   w=m.code[m.pc]
   if w>>26==0 and (w&63)==52: # TEQ: compiler divide-by-zero guard
    rs=(w>>21)&31;rt=(w>>16)&31
    assert not (m.pending_load and m.pending_load[0] in (rs,rt))
    assert m.r[rs]!=m.r[rt], 'native divide trap'
    pc=m.pc;m.code[pc]=0
    try:k.step()
    finally:m.code[pc]=w
   elif w>>26 in (34,38): # Little-endian LWL/LWR, paired-load forwarding.
    op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31
    imm=w&65535;imm=imm-65536 if imm&32768 else imm
    assert not (m.pending_load and m.pending_load[0]==rs)
    address=(m.r[rs]+imm)&0xffffffff;offset=address&3;word=m.get(address&~3)
    old=m.pending_load[1] if m.pending_load and m.pending_load[0]==rt else m.r[rt]
    value=merge(op,old,word,offset)
    pc=m.pc;m.code[pc]=0
    try:k.step()
    finally:m.code[pc]=w
    m.pending_load=(rt,value)
   elif w>>26 in (42,46): # Little-endian SWL/SWR, bounded RAM probe only.
    op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31
    assert not (m.pending_load and m.pending_load[0] in (rs,rt))
    imm=w&65535;imm=imm-65536 if imm&32768 else imm
    address=(m.r[rs]+imm)&0xffffffff;offset=address&3;old=m.get(address&~3);value=m.r[rt]
    word=merge(op,old,value,offset)
    m.put(address&~3,word)
    pc=m.pc;m.code[pc]=0
    try:k.step()
    finally:m.code[pc]=w
   else:k.step()
  except Exception as e:raise RuntimeError(hex(m.pc),hex(m.code[m.pc])) from e
 return dict(steps=n,result=k.signed(m.r[2]))
init=execute(sy['probe_init'],[]);assert init['result']==0
m.put(k.symbols['observer'],sy['probe_epochs'])
m.put(0x8012d4fc,0xfffffe);m.put(0x80150a90+29,0,1);m.put(0x80150a90+6,0,2)
first=execute(sy['probe_step'],[]);assert first['result']==0
assert m.get(0x80150a90+29,1)==1 and m.get(0x80150fc0,2)==100 and m.get(0x80150fc4,2)==610
env.writes.clear();flush=execute(0x800fdcc8,[])
first_mmio=[(a,s,v&((1<<(8*s))-1))for a,s,v in env.writes]
assert any(int(a,16)==0x1f801c04 and v==610 for a,s,v in first_mmio)
# Reassign voice0 to original foreign SE, then let next own allocation use voice1.
t0=m.get(0x80151230);prog0=m.get(0x801511a8);compact=m.get(prog0+8,2)
tone=t0+512*compact;sekey=(m.get(tone+6,1)+m.get(tone+7,1))//2
foreign=execute(0x800fea48,[0x21,0,0,sekey,127,64]);assert foreign['result']==1
execute(0x800fdcc8,[])
R=0x150a90;S=0x150fc0;D=0x150fa0
before=bytes(m.mem[R:R+54]),bytes(m.mem[S:S+16]),m.mem[D]
m.put(0x8012d4fc,0xfffffd);m.put(0x80150a90+54+29,0,1);m.put(0x80150a90+54+6,0,2)
second=execute(sy['probe_step'],[]);assert second['result']==0
assert before==(bytes(m.mem[R:R+54]),bytes(m.mem[S:S+16]),m.mem[D])
assert m.get(0x80150a90+54+29,1)==1 and m.get(0x80150fc0+16,2)==100
wheel=execute(sy['probe_wheel'],[]);assert wheel['result']==0
phase=execute(sy['probe_phase'],[]);assert phase['result']==0
assert m.get(0x80150fc4+16,2)==611 and m.get(0x80150fc0+16,2)==66
assert before==(bytes(m.mem[R:R+54]),bytes(m.mem[S:S+16]),m.mem[D])
env.writes.clear();execute(0x800fdcc8,[])
assert any(int(a,16)==0x1f801c14 and v==611 for a,s,v in env.writes)
stop=execute(sy['probe_stop'],[]);assert stop['result']==0
assert before==(bytes(m.mem[R:R+54]),bytes(m.mem[S:S+16]),m.mem[D])
late=execute(sy['probe_control'],[]);assert late['result']==-1
report=dict(scope='New paired-clock and layer-native adapter MIPS executed through original PS1 KeyOn/observer/Flush; authored instruction model with fake MMIO',
 init=init,first_step=first,flush=flush,foreign_se_assignment=foreign,second_step=second,per_voice_wheel=wheel,explicit_phase_refresh=phase,stop=stop,late_control_rejected=late,
 original_keyon_reached=True,own_pitch_mmio_verified=True,foreign_se_record_shadow_dirty_unchanged=True,
 limitations=['Not game installation or audible test','Serialized critical section stub; native interrupt coverage excluded',
 'Private allocator mask narrows selected voice','Synthetic one-region note stream; no quality/profile approval'])
(p/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
