"""Execute isolated release-tail C with original PS1 allocator/Flush.
Private prerequisite ELF/tool inputs only; fake MMIO, no media output or deployment.
See docs/PS1_RELEASE_TAIL.md for the existing-compiler build commands.
"""
import sys,contextlib,io,json,struct
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'tools'))
with contextlib.redirect_stdout(io.StringIO()):import verify_psf_reverb_contract as env
k=env.k;m=env.m
p=P/'private/release_tail_probe';elf=(p/'probe.elf').read_bytes();sy={line.split()[2]:int(line.split()[0],16)for line in (p/'symbols.txt').read_text().splitlines()if len(line.split())==3}
phoff=struct.unpack_from('<I',elf,28)[0];phsize,phcount=struct.unpack_from('<HH',elf,42)
for i in range(phcount):
 typ,off,va,pa,filesz,memsz,flags,align=struct.unpack_from('<8I',elf,phoff+i*phsize)
 if typ!=1:continue
 loc=va&0x1fffffff;m.mem[loc:loc+memsz]=elf[off:off+filesz]+bytes(memsz-filesz)
 if flags&1:
  for j in range(0,filesz-3,4):m.code[va+j]=struct.unpack_from('<I',elf,off+j)[0]
assert k.execute(sy['probe_init'],[])['result']==0
m.put(k.symbols['observer'],sy['probe_epochs'])
m.put(0x8012d4fc,0xfffffe);m.put(0x80150a90+29,0,1);m.put(0x80150a90+6,0,2)
on=k.execute(0x800fea48,[0,1,23,34,127,64]);assert on['result']==1
assert m.get(sy['probe_epochs'])==1
assert k.execute(sy['probe_claim'],[])['result']==0
# Flush pending claim/new-note flags before the own release, as normal use.
k.execute(0x800fdcc8,[])
stop=k.execute(sy['probe_stop'],[]);assert stop['result']==0
R=0x150a90;S=0x150fc0;D=0x150fa0
before_record=bytes(m.mem[R:R+54*24]);foreign_shadow=bytes(m.mem[S+16:S+384]);foreign_dirty=bytes(m.mem[D+1:D+24]);before_masks=[m.get(a)for a in (0x80150a80,0x80151188,0x80150a84)]
apply=k.execute(sy['probe_apply'],[]);assert apply['result']==0
assert before_record==bytes(m.mem[R:R+54*24]);assert foreign_shadow==bytes(m.mem[S+16:S+384]);assert foreign_dirty==bytes(m.mem[D+1:D+24]);assert before_masks==[m.get(a)for a in (0x80150a80,0x80151188,0x80150a84)]
assert m.get(0x80150fc0,2)==100 and m.get(0x80150fc2,2)==200 and m.get(0x80150fc4,2)==610
assert m.get(0x80150fa0,1)&5==5
env.writes.clear();flush=k.execute(0x800fdcc8,[])
writes=[(a,s,v&((1<<(8*s))-1))for a,s,v in env.writes]
voice0=[x for x in writes if 0x1f801c00<=int(x[0],16)<0x1f801c10]
assert voice0==[('0x1f801c04',2,610),('0x1f801c00',2,100),('0x1f801c02',2,200)],voice0
# Same tuple new allocation through actual observed original KeyOn.
again=k.execute(0x800fea48,[0,1,23,34,127,64]);assert again['result']==1
snapshot=bytes(m.mem[R:R+54*24]),bytes(m.mem[S:S+384]),bytes(m.mem[D:D+24]),[m.get(a)for a in (0x80150a80,0x80151188,0x80150a84)]
stale=k.execute(sy['probe_apply'],[]);assert stale['result']==-1
assert snapshot==(bytes(m.mem[R:R+54*24]),bytes(m.mem[S:S+384]),bytes(m.mem[D:D+24]),[m.get(a)for a in (0x80150a80,0x80151188,0x80150a84)])
# Original retained SE bank allocation on the same selected voice.
t0=m.get(0x80151230);prog0=m.get(0x801511a8);compact=m.get(prog0+8,2)
tone=t0+512*compact;sekey=(m.get(tone+6,1)+m.get(tone+7,1))//2
foreign=k.execute(0x800fea48,[0x21,0,0,sekey,127,64]);assert foreign['result']==1
assert m.get(0x80150a90+16,2)==0x21
snapshot=bytes(m.mem[R:R+54*24]),bytes(m.mem[S:S+384]),bytes(m.mem[D:D+24]),[m.get(a)for a in (0x80150a80,0x80151188,0x80150a84)]
foreign_stale=k.execute(sy['probe_apply'],[]);assert foreign_stale['result']==-1
assert snapshot==(bytes(m.mem[R:R+54*24]),bytes(m.mem[S:S+384]),bytes(m.mem[D:D+24]),[m.get(a)for a in (0x80150a80,0x80151188,0x80150a84)])
r=dict(scope='Actual MIPS release-tail extension + original allocator observer/Flush in authored instruction model; fake SPU MMIO',keyon=on,stop_capture=stop,tail_apply=apply,flush=flush,voice0_mmio=voice0,stale_after_same_tuple_allocation=stale,foreign_se_reallocation=foreign,stale_after_foreign_se=foreign_stale,foreign_shadow_dirty_record_masks_unchanged=True,limitations=['Not installed in game','Fake MMIO does not establish audible tail','Serialized harness does not establish native interrupt coverage','Allocator candidate mask narrowed only in private fixture'])
(p/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
