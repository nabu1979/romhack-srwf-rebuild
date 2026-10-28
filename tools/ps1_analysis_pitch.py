#!/usr/bin/env python3
"""Read-only PSF SsPitchFromNote table/formula fit; no game patch or audio claim."""
import argparse,json,struct,math
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('events',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 if 'private' not in a.output.resolve().parts:raise ValueError('private results only')
 b=a.exe.read_bytes();read=lambda address,count:struct.unpack_from('<'+str(count)+'H',b,address-0x80010000+2048)
 semitone=read(0x8012d92c,12);fine=read(0x8012d944,128)
 def pitch(key,center,shift):
  # For nonnegative shift<128, quotient=0; floor division expresses the
  # signed octave/remainder adjustment seen at 0x800ff79c..0x800ff7e4.
  octave,note=divmod(key-center,12);power=octave-2
  if power>=0:return 0x3fff
  product=(semitone[note]*fine[shift])>>16
  return (product+(1<<(-power-1)))>>(-power)
 events=json.loads(a.events.read_text())['notes'];groups={}
 for n in events:groups.setdefault((n['program'],n['sample_id']),set()).add((n['key'],n['spu_pitch_register']))
 out=[]
 for (program,sample),pairs in sorted(groups.items()):
  pairs=sorted(pairs);key,want=pairs[0]
  candidates=sorted((abs(pitch(key,c,f)-want),c,f)for c in range(128)for f in range(128))[:128]
  best=None
  for _,c,f in candidates:
   actual=[pitch(k,c,f)for k,w in pairs]
   if min(actual)<=0:continue
   errors=[abs(1200*math.log2(v/w))for v,(_,w)in zip(actual,pairs)]
   row=(max(errors),sum(errors),c,f,actual)
   if best is None or row[:2]<best[:2]:best=row
  err,_,center,shift,actual=best
  out.append(dict(program=program,sample=sample,center=center,shift=shift,max_abs_cents_vs_quantized_target=err,notes=[dict(key=k,target=w,pitch=v)for(k,w),v in zip(pairs,actual)]))
 result=dict(status='static_table_fit_not_audible_validation',formula_source_ram='0x800ff734',fits=out,max_abs_cents=max(r['max_abs_cents_vs_quantized_target']for r in out))
 a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(regions=len(out),max_abs_cents=result['max_abs_cents'])))
if __name__=='__main__':main()
