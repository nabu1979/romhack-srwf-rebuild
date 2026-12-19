"""Build one original diagnostic sample-cache entry, never reuse an old cache."""
from pathlib import Path
import argparse,hashlib,json,sys,time
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent;ROOT=P.parents[4]
sys.path.insert(0,str(ROOT/'srwf-code-recovery/tools'))
from ss_convert_layers import convert

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--record',type=int,required=True);a=ap.parse_args()
 if not 0<=a.record<65:raise ValueError('F record')
 gold=json.loads((P/'GOLDEN.json').read_text());inp=ROOT/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/BGM.BIN';raw=inp.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=gold['original_sha256']['BGM.BIN']:raise ValueError('original revision')
 base=ROOT/'srwf-recovery/private/timer-all65-drybuild';out=base/f'layer-{a.record}';out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
 expected=gold['sample_cache'][a.record]
 try:
  data,instruments,events,plans=convert(raw,a.record)
 except ValueError as exc:
  if expected['status']!='rejected' or str(exc)!=expected['reason']:raise
  row=dict(record=a.record,stages=dict(sample_conversion='failed'),expected_source_rejection=str(exc))
 else:
  if expected['status']!='pass':raise ValueError('expected diagnostic rejection was admitted')
  encoded=(json.dumps(instruments)+'\n').encode()
  if hashlib.sha256(data).hexdigest()!=expected['sample_sha256'] or hashlib.sha256(encoded).hexdigest()!=expected['instruments_sha256']:raise ValueError('fresh sample-converter output differs from pinned source result')
  (out/'samples.adpcm').write_bytes(data);(out/'instruments.json').write_bytes(encoded)
  row=dict(record=a.record,stages=dict(sample_conversion='pass'),sample_sha256=hashlib.sha256(data).hexdigest(),sample_bytes=len(data))
 row['seconds']=round(time.monotonic()-start,3);(out/'cache-row.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row),flush=True)
if __name__=='__main__':main()
