from pathlib import Path
import json
P=Path(__file__).resolve().parent;A=P.parent/'ss-recovered/layer-0';plans=json.loads((A/'shared-plans.json').read_text())['first'];mapping=json.loads((A/'native-mapping.json').read_text());supp=json.loads((A/'asset-supplement.json').read_text())
def fmt(a):return '{'+','.join(fmt(x)if isinstance(x,(list,tuple))else str(x)for x in a)+'}'
def arr(t,n,a):return 'static const '+t+' '+n+' = '+fmt(a)+';\n'
s='#include "layer_player.h"\nextern const struct slp_profile record0_profile;\n'
for name in ('first','steady'):s+=arr('uint8_t',name+'[]',list((A/(name+'.sfsc')).read_bytes()))+arr('uint8_t',name+'_groups[]',list((A/(name+'.groups')).read_bytes()))
s+=arr('struct sfl_region','regions[19]',[[r['source_program'],r['sample_id']]for r in plans['regions']]);s+=arr('struct sln_region','mapping[19]',[[r['source_program'],r['sample_id'],r['key_low'],r['key_high'],mapping[i]]for i,r in enumerate(plans['regions'])]);s+=arr('struct srwf_source_tempo_segment','tempo_segments[2]',supp['tempo_segments'])
s+='const struct sr_song record0_song={0,SR_LAYER_V2,15,19,first,sizeof first,&record0_profile,regions,19};\nconst struct sr_bank record0_bank={&record0_song,1};\nstatic struct srwf_source_tempo tempo;\n'
s+='struct lp_assets record0_assets={&record0_song,steady,sizeof steady,first_groups,steady_groups,sizeof first_groups,sizeof steady_groups,0,0,0,0,&tempo,mapping,19,0};\n'
s+='int record0_assets_init(void){return srwf_source_tempo_init(&tempo,tempo_segments,2,480,1,0,244480);}\n'
(P/'record0_assets.c').write_text(s)
