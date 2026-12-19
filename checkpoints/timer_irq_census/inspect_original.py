from pathlib import Path
import struct,sys,hashlib
from census import REG,SHA
b=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(b).hexdigest()==SHA
def decode(pc,w):
 op=w>>26;rs=REG[(w>>21)&31];rt=REG[(w>>16)&31];rd=REG[(w>>11)&31];imm=w&65535;si=imm-65536 if imm&32768 else imm;fn=w&63;sa=(w>>6)&31
 if w==0:return 'nop'
 if op in (2,3):return ('jal 'if op==3 else 'j ')+hex(((pc+4)&0xf0000000)|((w&0x3ffffff)<<2))
 if op in (4,5):return ('beq 'if op==4 else 'bne ')+f'{rs},{rt},'+hex(pc+4+si*4)
 if op in (1,6,7):return f'branch{op} {rs},{rt},'+hex(pc+4+si*4)
 if op in (8,9,10,11,12,13,14,15):return {8:'addi',9:'addiu',10:'slti',11:'sltiu',12:'andi',13:'ori',14:'xori',15:'lui'}[op]+f' {rt},{rs},{hex(imm) if op>=12 else si}'
 if op in (32,33,35,36,37,40,41,43):return {32:'lb',33:'lh',35:'lw',36:'lbu',37:'lhu',40:'sb',41:'sh',43:'sw'}[op]+f' {rt},{si}({rs})'
 if op==0:
  if fn in(0,2,3):return {0:'sll',2:'srl',3:'sra'}[fn]+f' {rd},{rt},{sa}'
  if fn in(8,9):return ('jr 'if fn==8 else 'jalr ')+f'{rs} -> {rd}'
  if fn in(32,33,34,35,36,37,38,39,42,43):return {32:'add',33:'addu',34:'sub',35:'subu',36:'and',37:'or',38:'xor',39:'nor',42:'slt',43:'sltu'}[fn]+f' {rd},{rs},{rt}'
 return f'undecoded op{op} fn{fn}'
for spec in sys.argv[2:]:
 a,z=map(lambda x:int(x,16),spec.split(':'))
 for pc in range(a,z,4):print(f'{pc:08x}: {decode(pc,struct.unpack_from("<I",b,pc-0x80010000+2048)[0])}')
