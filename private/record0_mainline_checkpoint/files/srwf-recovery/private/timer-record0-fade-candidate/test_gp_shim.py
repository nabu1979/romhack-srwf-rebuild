from pathlib import Path
import sys,json,struct,hashlib
ROOT=Path.cwd();P=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'));from test_psf_resident_loader import Machine,words
b=(P/'candidate/FCORE.BIN').read_bytes();m=json.loads((P/'candidate/build.json').read_text());s=m['symbols'];start=s['srwf_psf_play'];impl=s['srwf_psf_play_impl'];RET=0x80002000;cases=[]
for retval in (0,0xffffffff,7):
 r=[0xabc00000+i for i in range(32)];r[0]=0;r[4:7]=[3,1,2];r[28]=0x80145184;r[29]=0x801fffa8;r[31]=RET
 t=Machine(words(b[start-0x80200000:start-0x80200000+40],start),start,r[:]);sp=r[29]
 for a in range(sp-32,sp+16,4):t.put(a,0x55550000+a-sp)
 before=[t.get(a)for a in range(sp,sp+16,4)]
 while t.pc!=RET:
  if t.pc==impl:
   assert t.r[4:7]==[3,1,2] and t.r[29]==sp-24
   t.r[28]=0x801ffe70;t.r[2]=retval;t.pc=t.r[31];t.next_pc=t.pc+4
  else:t.step()
 assert t.r[28]==r[28] and t.r[29]==sp and t.r[2]==retval and t.r[31]==RET
 assert [t.get(a)for a in range(sp,sp+16,4)]==before
 assert not t.load_hazards
 cases.append(dict(return_value=hex(retval),gp_restored=True,native_home_untouched=True,args_unchanged=True))
report=dict(resident_sha256=hashlib.sha256(b).hexdigest(),cases=cases,scope='actual shim instructions, arbitrary callee GP clobber and success/error returns');(P/'gp-shim-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
