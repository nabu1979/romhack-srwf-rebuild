"""Private original SEcache0 finite SEQ/gate inventory; hashes/counts only.
No extracted asset/event bytes, RAM/state or music output are saved.
"""
from pathlib import Path
import sys,struct,hashlib,json,collections
P=Path(__file__).resolve().parent;ROOT=P
while not(ROOT/'srwf-code-recovery').is_dir():ROOT=ROOT.parent
PR=ROOT/'srwf-recovery/private';sys.path[:0]=[str(PR/'native-entry-reconstruction/compact31'),str(PR/'native-entry-reconstruction/loader'),str(PR/'reconstruction-v5/mapping-inventory/reference/tools')]
import disc_layout_compact as d,ps1_analysis_seq as parser
raw=(PR/'media-recovered/disc.bin').read_bytes();src=d.authenticate(raw,(PR/'media-recovered/disc.cue').read_bytes());_,r=src['by'][b'SE.BIN;1'];se=d._read(raw,d.both(r,2),d.both(r,10));assert hashlib.sha256(se).hexdigest()=='018a62ed7202c34cdf9b0f619ed7fc02de31bfa7d8f99d638e735fe2b1c1da86'
base=struct.unpack_from('<I',se)[0];vh=base+struct.unpack_from('<I',se,base)[0];seqfirst=base+8+struct.unpack_from('<I',se,base+8)[0];rows=[];hist=collections.Counter();bad=[]
for i,off in enumerate(range(base+8,seqfirst,4)):
 q=off+struct.unpack_from('<I',se,off)[0]
 if not(se[q:q+4]==b'pQES'):
  bad.append({'index':i,'status':'not_seq_magic'});continue
 m=parser.parse(se[q:vh]);active=collections.Counter();on=offn=0;cc=collections.Counter()
 for e in m['events']:
  if'status'not in e:continue
  kind=e['status']>>4;ch=e['status']&15;v=e['data'];
  if kind==9 and v[1]>0:active[ch,v[0]]+=1;on+=1
  elif kind==8 or kind==9 and v[1]==0:
   offn+=1
   if active[ch,v[0]]:active[ch,v[0]]-=1
  elif kind==11:cc[v[0],v[1]]+=1;hist[v[0],v[1]]+=1
 rows.append({'sequence_index':i,'events':len(m['events']),'note_on':on,'note_off':offn,'unmatched_note_on_at_end':sum(active.values()),'end_marker':bool(m['events'][-1].get('end')),'end_tick':m['events'][-1]['tick'],'controller_pairs':[{'number':k,'value':v,'count':n}for(k,v),n in sorted(cc.items())],'ppqn':m['ppqn'],'initial_tempo_us':m['initial_tempo_us']})
r={'status':'ORIGINAL_CACHE0_SEQ_GATE_INVENTORY_NOT_NATIVE_EXECUTION','SE_sha256':hashlib.sha256(se).hexdigest(),'sequence_parser_sha256':hashlib.sha256(Path(parser.__file__).read_bytes()).hexdigest(),'sequence_count':len(rows),'non_seq_table_entries':bad,'all_have_end_marker':all(x['end_marker']for x in rows),'all_on_events_have_explicit_off':all(x['unmatched_note_on_at_end']==0 for x in rows),'controller_pairs':[{'number':k,'value':v,'count':n}for(k,v),n in sorted(hist.items())],'sequences':rows,'limits':['OriginalF/SE assets authenticated privately; noasset/eventbytes exported','Parsed note-off/end presence is not yet native callback liveness or infinite-controller-loop proof','Exact GUI feedback cue/SEowner was not captured; this coversallcache0 SEQ entries']};(P/'menu-seq-liveness.json').write_text(json.dumps(r,indent=2)+'\n');print({k:r[k]for k in ['sequence_count','non_seq_table_entries','all_have_end_marker','all_on_events_have_explicit_off','controller_pairs']})
