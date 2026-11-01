#!/usr/bin/env python3
"""Compare an identified PS interval against SS full/dry using one global shift."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('compare','ps','ss_full','ss_dry','out'):p.add_argument('--'+n.replace('_','-'),type=Path,required=True)
 p.add_argument('--seconds',type=float,default=20)
 a=p.parse_args()
 if a.seconds<=0: p.error('positive interval required')
 expected='8d0a100fc3e66c1078267455247406cfabd428cefa09963f280b5fa6e8b1d94c'
 def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
 if sha(a.compare)!=expected:raise ValueError('comparison source identity mismatch')
 spec=importlib.util.spec_from_file_location('compare_audio',a.compare);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
 ps=c.read(a.ps);n=round(a.seconds*c.FS)
 if len(ps)<n:raise ValueError('PS recording too short')
 results={}
 for label,path in [('full',a.ss_full),('dry',a.ss_dry)]:
  r=c.compare(ps[:n],c.read(path));r['ps_over_ss_db']=20*math.log10(r['reference_rms']/r['capture_rms']);results[label]=r
 report={'status':'SHIFT_ONLY_MIX_COMPARISON_NOT_CAUSAL_FIDELITY_PROOF','inputs':{k:{'sha256':sha(v),'bytes':v.stat().st_size}for k,v in [('compare',a.compare),('ps',a.ps),('ss_full',a.ss_full),('ss_dry',a.ss_dry)]},'results':results,'interpretation':{'reference':'PS recording first requested seconds','capture':'SS rendering, searched for single global offset','corrections':'No time stretch or gain compensation','limits':['Source-driver rendering is not full-game SS capture.','Different master gain, allocation, timing and DSP state remain confounders.','Effect contribution is not proof that no notes are missing.']}}
 with a.out.open('x')as f:json.dump(report,f,indent=2);f.write('\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
