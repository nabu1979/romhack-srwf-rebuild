"""In-memory score rewrite and real existing C decoder/metadata tests.

No generated score or VAB is persisted. This is not audio or runtime acceptance.
"""
import copy, pathlib, struct, subprocess, tempfile, unittest
import route_plan as r

C=r'''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "srwf_layer_stream.h"
#include "srwf_layer_profile.h"
#include "layer_profile_v2.h"
#include "source_metadata.h"
#include "source_pitch.h"
#include "scsp_lfo.h"
extern const struct slp_profile record14_profile;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"failed line %d: %s\\n",__LINE__,#x);return 1;}}while(0)
static unsigned char* readfile(const char*p,long*n){FILE*f=fopen(p,"rb");unsigned char*b;if(!f)return 0;fseek(f,0,SEEK_END);*n=ftell(f);rewind(f);b=malloc(*n);if(!b||fread(b,1,*n,f)!=(size_t)*n){fclose(f);return 0;}fclose(f);return b;}
int main(int argc,char**argv){
 CHECK(argc==4);long size;unsigned char*b=readfile(argv[1],&size),*driver;long dsize;
 struct sfl_region rs[20];struct sfl_stream stream;struct sfl_cursor cursor;struct sfl_event e;unsigned i,note=0,bend=0;
 CHECK(b);for(i=0;i<17;i++){rs[i].program=record14_profile.regions[i].program;rs[i].sample=record14_profile.regions[i].sample;}
 for(i=17;i<20;i++){rs[i].program=11;rs[i].sample=i;}
 CHECK(sfl_open(&stream,b,size,15,20,rs,20)==0);sfl_begin(&cursor);
 while(sfl_next(&stream,&cursor,&e)==SFL_EVENT){
  if(e.kind==SFL_NOTE&&e.channel==12){CHECK(e.program==11&&e.key==78&&e.region>=17&&e.region<20&&e.sample==e.region&&e.pitch==2048);note++;}
  if(e.kind==SFL_BEND&&e.channel==12){CHECK(e.value==64);bend++;}
 }
 CHECK(note==3&&bend==189);free(b);
 driver=readfile(argv[2],&dsize);CHECK(driver&&dsize>0x3cf4+1536);
 struct srp_tables tables={driver+0x3c34,driver+0x3cf4,192,1536};
 struct slm_region m={128,181,0x7d00,2048,0,84,78,SLM_FIXED_SOURCE_TRAJECTORY};
 struct slp_region regions[20];struct slp_keyfit keys[139];struct slp_profile p=record14_profile;
 struct slp_state s;struct slm_input in;struct slfo_config original,lowered;struct slfo_state a,z;struct slfo_values values;uint16_t outpitch;
 CHECK(p.region_count==17&&p.key_count==136);memcpy(regions,p.regions,17*sizeof(*regions));memcpy(keys,p.keys,136*sizeof(*keys));
 for(i=17;i<20;i++){
  regions[i]=regions[13];regions[i].sample=i;regions[i].low=regions[i].high=78;regions[i].lfo&=~(7u<<8);
  keys[136+i-17]=(struct slp_keyfit){i,78,0x0cff,0x5fec};CHECK(slm_validate(&m,&regions[i])==0);
 }
 p.regions=regions;p.region_count=20;p.keys=keys;p.key_count=139;CHECK(slp2_init(&s,&p)==0);
 CHECK(slm_source(&tables,&m,78,0,&in)==0&&in.source_pitch==0x79a8);
 CHECK(slm_source(&tables,&m,78,48,&in)<0);CHECK(slm_source(&tables,&m,77,0,&in)<0);
 CHECK(slfo_decode(0x7de0,&original)==0&&slfo_decode(0x7d00,&lowered)==0);
 for(i=0;i<256;i++){a.counter=i;a.timer=1;z=a;CHECK(slfo_advance(&a,&original,1377)==0);CHECK(slfo_advance(&z,&lowered,1377)==0);CHECK(a.counter==z.counter&&a.timer==z.timer);CHECK(slfo_sample(&z,&lowered,0x79a8,0,1,&values)==0);CHECK(values.pitch_add==0&&values.amp_attenuation==0);CHECK(slfo_spu_pitch(values.source_step_q14,128,181,&outpitch)==0&&outpitch==2048);}
 struct sfl_event control={0},old={0},neo={0};struct svs_values ov,nv;
 control.kind=SFL_PROGRAM;control.channel=12;control.program=11;CHECK(slp2_control(&s,&control)==0);
 old.kind=neo.kind=SFL_NOTE;old.channel=neo.channel=12;old.program=neo.program=11;old.key=neo.key=78;old.velocity=neo.velocity=118;old.region=13;old.sample=13;neo.region=17;neo.sample=17;
 for(i=0;i<128;i++){
  control.kind=SFL_CONTROLLER;control.controller=7;control.value=i;CHECK(slp2_control(&s,&control)==0);
  control.controller=11;control.value=127-i;CHECK(slp2_control(&s,&control)==0);
  control.controller=10;control.value=i;CHECK(slp2_control(&s,&control)==0);
  CHECK(slp2_values(&s,&old,2048,0,&ov)==0&&slp2_values(&s,&neo,2048,0,&nv)==0);
  CHECK(ov.left==nv.left&&ov.right==nv.right&&ov.pitch==2048&&nv.pitch==2048&&ov.adsr1==nv.adsr1&&ov.adsr2==nv.adsr2);
 }
 free(driver);(void)argv[3];return 0;
}
'''

class ConverterOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=r.load(); cls.inputs={k:(r.CACHE/f).read_bytes() for k,f in [('first','first.sfsc'),('loop','steady.sfsc')]}
    def test_rewrite_is_bounded_preserves_all_other_bytes(self):
        for kind,raw in self.inputs.items():
            out,e=r.rewrite_stream(raw,kind,self.plan);orig=r.notes_wire(raw);new=r.notes_wire(out)
            allowed=set()
            for route in self.plan['routes']:
                note=next(n for n in orig['notes'] if n['index']==route['wire'][kind]['index']);allowed.update(range(note['body_offset']+3,note['body_offset']+8))
            for bend in orig['bends']:
                if bend['channel']==self.plan['exclusive_channel']:allowed.update(range(bend['body_offset'],bend['body_offset']+2))
            self.assertTrue(all(a==b or i in allowed for i,(a,b) in enumerate(zip(raw,out))))
            self.assertEqual(e['neutralized_bends'],189)
            self.assertEqual([n['region'] for n in new['notes'] if n['channel']==12],[17,18,19])
            self.assertTrue(all(b['value']==64 for b in new['bends'] if b['channel']==12))
    def test_rewrite_rejects_bad_hash_and_bad_note(self):
        raw=self.inputs['first'];bad=bytearray(raw);bad[-1]^=1
        with self.assertRaisesRegex(ValueError,'unrecognized'):r.rewrite_stream(bytes(bad),'first',self.plan)
        plan=copy.deepcopy(self.plan);plan['routes'][0]['source_sample']=0
        with self.assertRaisesRegex(ValueError,'identity'):r.rewrite_stream(raw,'first',plan)
    def test_other_channel_note_and_tail_overlap_refused(self):
        plans=copy.deepcopy(self.plans());notes=plans['first']['notes'];n=copy.deepcopy(next(x for x in notes if x['region_id']==13));n['region_id']=0;n['tick']=2000;notes.append(n)
        streams={k:r.notes_wire(v) for k,v in self.inputs.items()}
        with self.assertRaisesRegex(ValueError,'other notes'):r.build_plan(plans,streams,324324,480,17,17)
        plans=copy.deepcopy(self.plans())
        for side in ('first','loop'):
            q=[x for x in plans[side]['notes'] if x['region_id']==13];q[1]['tick']=1000
        with self.assertRaisesRegex(ValueError,'overlaps'):r.build_plan(plans,streams,324324,480,17,17)
        streams=copy.deepcopy(streams);streams['loop']['bends'][0]['value']^=1
        with self.assertRaisesRegex(ValueError,'source/wire bend mismatch'):r.build_plan(self.plans(),streams,324324,480,17,17)
    @staticmethod
    def plans():
        import json
        return json.loads((r.CACHE/'shared-plans.json').read_text())
    def test_existing_c_decoder_guard_oscillator_and_gain(self):
        root=r.ROOT;tool=r.TOOLS;driver=root/'srwf-code-recovery/driver';native=root/'srwf-recovery/private/native-entry-reconstruction/src'
        with tempfile.TemporaryDirectory() as tmp:
            t=pathlib.Path(tmp);(t/'check.c').write_text(C);exe=t/'check'
            sources=[driver/'srwf_layer_stream.c',tool/'runtime_profile/layer_profile_v2.c',tool/'runtime_lfo_bridge/source_metadata.c',tool/'runtime_lfo/source_pitch.c',tool/'lfo/scsp_lfo.c',root/'srwf-recovery/private/family-pack-work/build-01/profile-14.c']
            cmd=['cc','-std=c99','-Wall','-Wextra','-Werror','-I'+str(driver),'-I'+str(tool/'runtime_profile'),'-I'+str(tool/'runtime_lfo_bridge'),'-I'+str(tool/'runtime_lfo'),'-I'+str(tool/'lfo'),str(t/'check.c'),*[str(x) for x in sources],'-o',str(exe)]
            subprocess.run(cmd,check=True,capture_output=True,text=True)
            src=root/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK'
            for kind,raw in self.inputs.items():
                output,_=r.rewrite_stream(raw,kind,self.plan);(t/'stream').write_bytes(output)
                subprocess.run([str(exe),str(t/'stream'),str(src),kind],check=True,capture_output=True,text=True)

if __name__=='__main__':unittest.main(verbosity=2)
