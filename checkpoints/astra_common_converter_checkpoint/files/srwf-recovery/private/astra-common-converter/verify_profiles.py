"""Host execution of existing native profile/stream code on all new exact assets.
This checks ABI, event lookup and pitch bounds, not native SPU allocation/audio.
"""
from pathlib import Path
import json,subprocess,hashlib,tempfile,argparse
P=Path(__file__).resolve().parent;ROOT=P.parents[2];DRIVER=ROOT/'srwf-code-recovery/driver'
parser=argparse.ArgumentParser();parser.add_argument('--batch',type=Path,default=P/'common-exact-batch-v2');parser.add_argument('--records');parser.add_argument('--output',type=Path,default=P/'native-profile-verification.json');options=parser.parse_args()
batch=options.batch.resolve();report=json.loads((batch/'batch-report.json').read_text());rows=[]
selected=report['asset_candidates']if options.records is None else [int(x)for x in options.records.split(',')]
source=r'''
#include <stdio.h>
#include <stdlib.h>
#include "srwf_layer_profile.h"
#include PROFILE_FILE
int main(int argc,char**argv){
 struct slp_state state;struct sfl_region*r;unsigned pass,notes=0,controls=0,values=0;int result;
 if(slp_init(&state,&PROFILE))return 10;
 r=malloc(PROFILE.region_count*sizeof*r);
 for(unsigned i=0;i<PROFILE.region_count;i++){r[i].program=PROFILE.regions[i].program;r[i].sample=PROFILE.regions[i].sample;}
 for(pass=2;pass<(unsigned)argc;pass++){
  FILE*f=fopen(argv[pass],"rb");unsigned char*data;long size;struct sfl_stream stream;struct sfl_cursor c;struct sfl_event e;
  if(!f)return 11;fseek(f,0,SEEK_END);size=ftell(f);rewind(f);data=malloc(size);if(fread(data,1,size,f)!=(size_t)size)return 12;fclose(f);
  if(sfl_open(&stream,data,size,PROFILE.program_count,atoi(argv[1]),r,PROFILE.region_count))return 13;sfl_begin(&c);
  while((result=sfl_next(&stream,&c,&e))==SFL_EVENT){
   if(e.kind==SFL_NOTE){
    unsigned mod=slp_onset_mod(&state,e.region);struct svs_values v;
    for(unsigned p=0;p<16;p++){if(slp_values(&state,&e,mod,p*0x10000000u,&v)){fprintf(stderr,"note failure pass%u tick%u region%u key%u pitch%u phase%u\n",pass,e.tick,e.region,e.key,e.pitch,p);return 14;}values++;}
    notes++;
   }else{int x=slp_control(&state,&e);if(x<0)return 15;controls++;}
  }
  if(result!=SFL_END)return 16;free(data);
 }
 printf("{\"notes\":%u,\"controls\":%u,\"phase_values\":%u}\n",notes,controls,values);free(r);return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='f-profile-')as tmp:
 tmp=Path(tmp);(tmp/'probe.c').write_text(source)
 for rec in selected:
  out=batch/f'record-{rec}';profile=json.loads((out/'stream-profile.json').read_text())
  exe=tmp/f'probe{rec}'
  subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-O2','-I',str(DRIVER),f'-DPROFILE_FILE="{out}/profile.c"',f'-DPROFILE=record{rec}_profile',str(tmp/'probe.c'),str(DRIVER/'srwf_layer_profile.c'),str(DRIVER/'srwf_layer_stream.c'),'-o',str(exe)],check=True)
  args=[str(exe),str(profile['sample_count']),str(out/'first.sfsc')]
  if(out/'steady.sfsc').exists():args.extend([str(out/'steady.sfsc')]*2) # state carried twice, no reset
  p=subprocess.run(args,capture_output=True,text=True)
  row=dict(record=rec,returncode=p.returncode,stderr=p.stderr)
  if p.returncode==0:row.update(json.loads(p.stdout))
  rows.append(row);print(json.dumps(row),flush=True)
final=dict(status='PASS'if all(x['returncode']==0 for x in rows)else'FAIL',records=rows,
           notes=sum(x.get('notes',0)for x in rows),phase_values=sum(x.get('phase_values',0)for x in rows),
           limits=['Original C profile init and SFSC decode; first plus two steady traversals with controller state carry.',
                   '16 onset LFO phase values per note. Not live-tail/LFO CC1 state or hardware/voice-competition validation.'])
options.output.write_text(json.dumps(final,indent=2)+'\n')
