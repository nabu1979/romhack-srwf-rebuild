"""Re-execute saved all65 loader instructions; BIOS/CRC are explicit stubs.
No media/game emulation, no RAM export. All modeled RAM is synthetic host state.
"""
from pathlib import Path
import hashlib,json,struct,sys,zlib
P=Path(__file__).resolve().parent;ROOT=P.parents[3]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from test_psf_resident_loader import Machine
import loader_index as l
TARGET=ROOT/'srwf-recovery/private/reconstruction-v5/mapping-inventory/inputs/ps-f/files/SLPS_017.27'

def fixture(size,block=True):
 target=TARGET.read_bytes();assert l.sha(target)==l.ORIGINAL_SHA
 aux=bytearray((i*13+7)&255 for i in range(size))
 # Valid synthetic80-entry archive table; not a game song mapping.
 index=b''.join(struct.pack('<II',640,644)for _ in range(80))
 aux[4096:4736]=index
 patches=[(a,l.word(target,a-0x80010000+2048),0x08080000)for a in (0x80054b2c,0x800fabb0)]
 args=dict(init_entry=0x80200000,code_ranges=[(0x80200000,0x80200004)])
 if block:args.update(index_source=0x80201000,index_archive_size=1280,archive_policy='repacked-stop')
 c=l.make_contract(target,bytes(aux),patches,**args)
 return target,bytes(aux),c,l.generate(c)

class Ram(Machine):
 def __init__(self,code,entry,two=False):
  super().__init__(code,entry);self.ram=bytearray(0x800000);self.two=two
 def address(self,a):
  a&=0xffffffff
  if 0xa0000000<=a<0xa0800000:a=0x80000000+(a-0xa0000000)%(0x200000 if self.two else 0x800000)
  if not 0x80000000<=a<0x80800000:raise AssertionError(hex(a))
  return a-0x80000000
 def put(self,a,v,size=4):
  p=self.address(a);self.ram[p:p+size]=(v&((1<<(size*8))-1)).to_bytes(size,'little')
 def get(self,a,size=4):
  assert a%size==0,(hex(a),size)
  p=self.address(a);return int.from_bytes(self.ram[p:p+size],'little')
 def data(self,a,n):p=self.address(a);return self.ram[p:p+n]
 def write(self,a,b):p=self.address(a);self.ram[p:p+len(b)]=b

def run(size,fault='none',block=True,irq_initial=1,copy_accelerated=False):
 target,aux,c,g=fixture(size,block);labels=g['labels'];m=Ram({r['pc']:r['word']for r in g['rows']},l.BASE,fault=='two_mib')
 m.r[29]=0x801fff00;m.r[31]=0x80002000;initial=m.r[:];m.write(l.STAGING,g['exe'][2048:])
 probes=[(labels['probe_word']|0x20000000)+i*0x200000 for i in range(4)]
 for i,a in enumerate(probes):m.put(a,0x31415926+i)
 before=[m.get(a)for a in probes];probe_checked=False
 files={'cdrom:\\SLPS_017.27;1':target,'cdrom:\\FCORE.BIN;1':aux}
 if fault=='missing_aux':del files['cdrom:\\FCORE.BIN;1']
 for f,off in [('corrupt_aux',0),('second_corrupt',32768),('last_corrupt',len(aux)-1)]:
  if fault==f:files['cdrom:\\FCORE.BIN;1']=aux[:off]+bytes([aux[off]^1])+aux[off+1:]
 if fault=='first_short':files['cdrom:\\FCORE.BIN;1']=aux[:32767]
 if fault=='short_aux':files['cdrom:\\FCORE.BIN;1']=aux[:-1]
 if fault=='short_body':files['cdrom:\\SLPS_017.27;1']=target[:-1]
 for f,off in [('bad_header',0),('corrupt_body',2048)]:
  if fault==f:files['cdrom:\\SLPS_017.27;1']=target[:off]+bytes([target[off]^1])+target[off+1:]
 fd={};reads=[];irq=irq_initial;flush=0;setmem=[];init=0;mutated=False;steps=0;copies=0
 hooks={p[0]for p in c['patches']};published=[];indexstores=[]
 while m.pc not in (c['entry'],labels['diagnostic_stop']):
  steps+=1;assert steps<2000000,(fault,hex(m.pc),steps)
  if m.pc in (labels['capability_verified'],labels['fallback']) and not probe_checked and setmem:
   assert [m.get(a)for a in probes]==before;probe_checked=True
  if fault=='copy_corruption' and m.pc==labels['copied_crc_begin'] and not mutated:m.put(c['aux_base'],0xbad);mutated=True
  if fault=='last_preimage' and m.pc==labels['preimage_loop'] and not mutated:m.put(c['patches'][-1][0],0xbad);mutated=True
  if fault=='bad_index_before' and m.pc==labels.get('pre_init_index_loop') and not mutated:m.put(l.INDEX_DESTINATION,0xbad);mutated=True
  if m.pc==c['init_entry']:
   assert irq==0 and flush==1 and not published and not indexstores
   init+=1;ra=m.r[31]
   if fault=='init_index_corrupt':m.put(l.INDEX_DESTINATION,0xbad)
   if fault=='init_scalar_corrupt':m.put(c['patches'][-1][0],0xbad)
   if fault=='init_source_corrupt':m.put(c['index_block']['source'],0xbad)
   for r in [1,*range(2,16),24,25]:m.r[r]=0xcafe0000+r
   m.r[2]=0 if fault=='init_failure' else 1;m.pc=ra;m.next_pc=ra+4
  elif m.pc in (0xa0,0xb0,labels['crc32']):
   assert m.pending_load is None;ra=m.r[31];args=m.r[4:7];value=0
   if m.pc==labels['crc32']:value=zlib.crc32(m.data(args[0],args[1]))
   elif m.pc==0xa0:
    if m.r[9]==0x44:flush+=1
    elif m.r[9]==0x9f:setmem.append(args[0])
    else:raise AssertionError('A0')
   else:
    assert irq==1
    if m.r[9]==0x32:
     a=args[0];name=''
     while m.get(a,1):name+=chr(m.get(a,1));a+=1
     value=-1
     if name in files:value=max([2,*fd])+1;fd[value]=[name,0]
    elif m.r[9]==0x34:
     name,pos=fd[args[0]];assert pos%2048==0 and args[2]%2048==0 and args[1]+args[2]<=0x80200000
     if 'FCORE' in name:assert args[1]==l.STAGING and args[2]<=32768
     b=files[name][pos:pos+args[2]];m.write(args[1],b);fd[args[0]][1]+=len(b);value=len(b);reads.append((name,pos,args[2]))
    elif m.r[9]==0x36:del fd[args[0]]
    else:raise AssertionError('B0')
   for r in [1,*range(2,16),24,25]:m.r[r]=0xcafe0000+r
   m.r[2]=value&0xffffffff;m.r[31]=ra;m.pc=ra;m.next_pc=ra+4
  elif m.code[m.pc]==12:
   if m.r[4]==1:m.r[2]=irq;irq=0
   elif m.r[4]==2:irq=1
   else:raise AssertionError('syscall')
   m.pc=m.next_pc;m.next_pc+=4
  elif copy_accelerated and m.pc==labels['copy_loop']:
   assert irq==0;count=m.r[19]*4;m.write(m.r[18],m.data(m.r[17],count));m.r[17]+=count;m.r[18]+=count;m.r[19]=0
   m.pc=labels['copy_done'];m.next_pc=m.pc+4;copies+=1
  else:
   n=len(m.writes);m.step()
   for a,width,v in m.writes[n:]:
    if a in hooks:assert irq==0;published.append(a)
    if l.INDEX_DESTINATION<=a<l.INDEX_DESTINATION+l.INDEX_BYTES:assert irq==0;indexstores.append(a)
  # Keep finite instruction history; logical instruction count retained separately.
  if len(m.executed)>10000:m.executed.clear()
 success=fault=='none';assert len(published)==(len(hooks)if success else 0),(fault,published)
 assert len(indexstores)==(160 if success and block else 0),(fault,len(indexstores))
 assert not m.load_hazards and not fd
 for row in g['rows']:
  if row['pc']!=labels['probe_word']:assert m.get(row['pc'])==row['word']
 if success:
  assert m.pc==c['entry'] and init==1 and flush==2 and irq==irq_initial
  assert all(m.r[l.R[r]]==initial[l.R[r]]for r in l.PRESERVE+['sp'])
  assert bytes(m.data(c['aux_base'],len(aux)))==aux
  if block:assert bytes(m.data(l.INDEX_DESTINATION,640))==aux[4096:4736]
 elif block:assert m.pc==labels['diagnostic_stop'] and irq==0
 elif fault not in ('short_body','bad_header','corrupt_body','last_preimage'):assert m.pc==c['entry'] and setmem==[8,2] and irq==irq_initial
 if fault=='two_mib':assert not any('FCORE' in x[0]for x in reads)
 return dict(size=size,fault=fault,index_policy=block,initial_irq=irq_initial,instructions=steps,copy_accelerated_chunks=copies,init_calls=init,hook_stores=len(published),index_stores=len(indexstores),wrapper_bytes=g['code_data_bytes'],load_hazards=0,aux_reads=sum('FCORE' in x[0]for x in reads))

def main():
 faults=['none','missing_aux','first_short','short_aux','corrupt_aux','second_corrupt','last_corrupt','short_body','bad_header','corrupt_body','two_mib','copy_corruption','last_preimage','bad_index_before','init_failure','init_index_corrupt','init_scalar_corrupt','init_source_corrupt']
 rows=[]
 for f in faults:
  rows.append(run(65536,f));print(f,flush=True)
 rows.append(run(67584,irq_initial=0))
 for size in (204800,0x400000):rows.append(run(size,copy_accelerated=True))
 for f in ('none','missing_aux','init_failure','two_mib'):rows.append(run(65536,f,block=False))
 # Refuse nonsensical/malleable loader contracts before any machine execution.
 _,_,c,g=fixture(65536)
 from copy import deepcopy
 for alter in (lambda x:x.update(aux_size=0x400800),lambda x:x['chunks'][0].update(size=2048),lambda x:x.update(reserved_end=0x80800000),lambda x:x['index_block'].update(source=0x80200000),lambda x:x.update(archive_policy='preserved-native')):
  v=deepcopy(c);alter(v)
  try:l.generate(v)
  except ValueError:pass
  else:raise AssertionError('invalid contract admitted')
 crc_cases=[]
 for length in (0,1,15,16,257,2048):
  m=Ram({r['pc']:r['word']for r in g['rows']},g['labels']['crc32'])
  m.write(l.STAGING,g['exe'][2048:]);data=bytes((i*73+31)&255 for i in range(length));m.write(0x80020000,data)
  m.r[4]=0x80020000;m.r[5]=length;m.r[31]=0x80001000;steps=0
  while m.pc!=0x80001000:m.step();steps+=1;assert steps<100000
  assert m.r[2]==zlib.crc32(data) and not m.load_hazards;crc_cases.append(dict(length=length,instructions=steps))
 report=dict(status='PASS_SAVED_LARGE_INDEX_LOADER_MODEL',source_sha256=l.sha((P/'loader_index.py').read_bytes()),saved_source_unchanged=(P/'loader_index.py').read_bytes()==(ROOT/'srwf-recovery/private/astra-common-converter/all65-package/loader_index.py').read_bytes(),cases=rows,actual_crc_instruction_cases=crc_cases,invalid_contract_refusals=5,limits=['Synthetic MIPS-I instruction model, not BIOS/game/hardware execution.','BIOS I/O, init and CRC calls explicitly stubbed; copies execute actual instructions except larger-size marked counted-loop stress cases.','4MiB cap unchanged; no6MiB expansion attempted.','Synthetic index rows are not PS/SS cue mapping.'])
 (P/'test-report.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
if __name__=='__main__':main()
