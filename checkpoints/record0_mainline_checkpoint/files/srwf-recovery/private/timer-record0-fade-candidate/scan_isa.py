from pathlib import Path
import struct,json,collections,hashlib,subprocess
P=Path(__file__).resolve().parent;m=json.loads((P/'candidate/build.json').read_text());b=(P/'candidate/FCORE.BIN').read_bytes();counts=collections.Counter();bad=[];padding=[]
functions=[]
for line in subprocess.check_output(["nm","-S","-n",str(P/"resident.elf")],text=True).splitlines():
 x=line.split()
 if len(x)==4 and x[2] in ("T","t"):functions.append((int(x[0],16),int(x[0],16)+int(x[1],16)))
ops={2,3,4,5,6,7,8,9,10,11,12,13,14,15,32,33,34,35,36,37,38,40,41,42,43,46};fn={0,2,3,4,6,7,8,9,12,13,16,17,18,19,24,25,26,27,32,33,34,35,36,37,38,39,42,43}
for lo,hi in m['contract']['code_ranges']:
 for a in range(lo,hi,4):
  w=struct.unpack_from('<I',b,a-0x80200000)[0];op=w>>26;counts[str(op)]+=1
  good=op in ops or op==0 and w&63 in fn or op==1 and (w>>16)&31 in (0,1,16,17) or op==16 and ((w>>21)&31 in (0,4) or w==0x42000010)
  if not good:
   if w==0x04170001 and not any(lo<=a<hi for lo,hi in functions):padding.append(a)
   else:bad.append([hex(a),hex(w)])
assert not bad,bad
for lo,hi in m['contract']['code_ranges']:
 for a in range(lo,hi,4):
  w=struct.unpack_from('<I',b,a-0x80200000)[0];op=w>>26;dest=None
  if op in (2,3):dest=((a+4)&0xf0000000)|((w&0x3ffffff)<<2)
  elif op in (1,4,5,6,7):
   imm=w&65535;dest=a+4+4*(imm-65536 if imm&32768 else imm)
  if a not in padding:assert dest not in padding,('branch to alignment fill',hex(a))
r=dict(resident_sha256=hashlib.sha256(b).hexdigest(),executable_words=sum(counts.values()),opcode_counts=counts,unknown_or_post_mips1_function_opcodes=bad,linker_nonfunction_trap_padding=[hex(x) for x in padding],direct_controlflow_never_targets_padding=True,scope='MIPS-I integer/COP0 opcode whitelist; not complete runtime or branch proof',tempo_tu_no_check_zero_division=True,source_zero_divisors_still_explicitly_rejected=True);(P/'isa-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
