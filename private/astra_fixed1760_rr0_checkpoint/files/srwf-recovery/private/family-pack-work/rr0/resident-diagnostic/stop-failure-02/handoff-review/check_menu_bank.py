from pathlib import Path
import hashlib,json,struct,sys
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
PRIVATE=ROOT/'srwf-recovery/private';sys.path[:0]=[str(PRIVATE/'native-entry-reconstruction/loader'),str(PRIVATE/'native-entry-reconstruction/compact31'),str(PRIVATE/'astra-common-converter/all65-package')]
import disc_layout_compact as disc
raw=(PRIVATE/'media-recovered/disc.bin').read_bytes();cue=(PRIVATE/'media-recovered/disc.cue').read_bytes();auth=disc.authenticate(raw,cue)
_,r=auth['by'][b'SE.BIN;1'];lba=disc.both(r,2);size=disc.both(r,10);assert(lba,size)==(71483,6057464)
se=disc._read(raw,lba,size);assert hashlib.sha256(se).hexdigest()=='018a62ed7202c34cdf9b0f619ed7fc02de31bfa7d8f99d638e735fe2b1c1da86'
a,b=struct.unpack_from('<II',se,0);h=se.find(b'pBAV',a,b+8);assert h==9028
version,total=struct.unpack_from('<I',se,h+4)[0],struct.unpack_from('<I',se,h+12)[0]
programs,tones,samples=struct.unpack_from('<HHH',se,h+18);assert(version,programs,tones,samples,total)==(7,39,39,29,113664)
tab=h+32+128*16+programs*16*32;sz=struct.unpack_from('<256H',se,tab);vbstart=tab+512
rows=[];cur=vbstart
for i in range(1,samples+1):
 n=sz[i]*8;data=se[cur:cur+n];assert n and n%16==0
 repeat=None;seen=set();pos=0;unsafe=False;termination=False;loop=False;first_loop_start=None
 while True:
  if pos in seen:loop=True;break
  if pos<0 or pos>=n:unsafe=True;break
  seen.add(pos);flags=data[pos+1]
  if flags&4:repeat=pos;first_loop_start=first_loop_start if first_loop_start is not None else pos//16
  if flags&1:
   if flags&2:
    if repeat is None:unsafe=True;break
    pos=repeat
   else:termination=True;break
  else:pos+=16
 # Noise ignores end+mute; require its repeat target is also already local.
 noise_repeat=None;noise_seen=set();noise_pos=0;noise_safe=True
 while True:
  if noise_pos in noise_seen:break
  if noise_pos<0 or noise_pos>=n:noise_safe=False;break
  noise_seen.add(noise_pos);nf=data[noise_pos+1]
  if nf&4:noise_repeat=noise_pos
  if nf&1:
   if noise_repeat is None:noise_safe=False;break
   noise_pos=noise_repeat
  else:noise_pos+=16
 rows.append({'sample':i,'bank_byte_offset':cur-vbstart,'bytes':n,'noise_enabled_also_confined':noise_safe,'blocks_visited':len(seen),'safe_without_inherited_repeat':not unsafe,'terminates':termination,'confined_loop':loop,'first_block_loop_start':bool(data[1]&4),'first_loop_start_block':first_loop_start,'sample_sha256':hashlib.sha256(data).hexdigest()})
 cur+=n
report={'status':'CACHE0_ADPCM_ADDRESS_CLOSURE_CHECK','SE_sha256':hashlib.sha256(se).hexdigest(),'original_authenticated':True,'cache':0,'version':version,'programs':programs,'tones':tones,'samples':samples,'vab_declared_bytes':total,'computed_vh_bytes':vbstart-h,'computed_vb_bytes':cur-vbstart,'computed_total_bytes':cur-h,'all_samples_safe_without_inherited_repeat':all(x['safe_without_inherited_repeat']for x in rows),'all_samples_noise_mode_also_confined':all(x['noise_enabled_also_confined']for x in rows),'sample_results':rows,'limits':['Cache0 identity authenticated; actual runtime menu cue/cache/program not observed','Static ADPCM read-address closure, no audio decode/export or runtime acceptance']}
(P/'menu-bank-closure.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='sample_results'}));print({'unsafe_samples':[r['sample']for r in rows if not r['safe_without_inherited_repeat']],'first_block_loop_start_count':sum(x['first_block_loop_start']for x in rows)})
