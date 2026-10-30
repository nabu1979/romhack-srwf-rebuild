import copy, hashlib, pathlib, struct, subprocess, tempfile, unittest
import route_plan as route, derive_profile as d

C=r'''#include <stdio.h>
#include "srwf_layer_profile.h"
#include "layer_profile_v2.h"
#include "source_metadata.h"
extern const struct slp_profile record14_profile;
#define C(x) do {if(!(x)){fprintf(stderr,"fail line %d\\n",__LINE__);return 1;}}while(0)
int main(void){struct slp_state s;struct slm_region m={128,181,0x7d00,2048,0,84,78,1};unsigned i;const struct slp_profile*p=&record14_profile;
 C(p->region_count==20&&p->key_count==139&&p->program_count==15);C(slp2_init(&s,p)==0);
 C(p->regions[13].program==11&&p->regions[13].sample==13&&p->regions[13].lfo==65282);
 C(p->regions[14].program==12&&p->regions[14].sample==14&&p->regions[16].sample==16);
 for(i=17;i<20;i++){const struct slp_region*r=&p->regions[i];C(r->program==11&&r->sample==i&&r->low==78&&r->high==78&&r->lfo==63490);C(slm_validate(&m,r)==0);}
 for(i=136;i<139;i++)C(p->keys[i].region==i-119&&p->keys[i].key==78&&p->keys[i].adsr1==0x0cff&&p->keys[i].adsr2==0x5fec);
 return 0;}
'''

class DerivedTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.plan=route.load();cls.base=d.load_base();cls.cid=hashlib.sha256(b'PRIVATE_TEST_ID_NOT_PRODUCTION').digest()
 def test_metadata_keeps_original_and_exact_fixed_guard(self):
  out=d.derive_metadata(self.base['metadata-14.bin'],self.plan);self.assertEqual(out[:272],self.base['metadata-14.bin']);self.assertEqual(len(out),320)
  for i in range(3):self.assertEqual(struct.unpack_from('<IIHHbBBB',out,272+i*16),(128,181,0x7d00,2048,0,84,78,1))
 def test_descriptor_exact_and_new_identity(self):
  out=d.derive_assets(self.base['assets.c'],self.plan,self.cid).decode()
  self.assertIn('r14_source_lfo[20]',out);self.assertIn('r14_mapping,20,0',out)
  self.assertIn('{14,SR_LAYER_V2,15,20,r14_first,32237,&record14_profile,r14_regions,20}',out)
  self.assertIn('{11,19,78,78,{-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,19,-1,-1,-1}}',out)
  self.assertNotIn('catalog_build_id[32]={45,211,238,177',out)
  with self.assertRaisesRegex(ValueError,'identity'):d.derive_assets(self.base['assets.c'],self.plan,b'x')
  original=bytes.fromhex('2dd3eeb16d760df89f6ec44a3d83c34d2bebd87aefbfb52acd5c7a0b1ece56ab')
  with self.assertRaisesRegex(ValueError,'cannot reuse original'):d.derive_assets(self.base['assets.c'],self.plan,original)
 def test_assembly_only_rebinds_three_labels(self):
  out=d.rewrite_stream_assembly(self.base['streams.S'],'/tmp/a','/tmp/b','/tmp/c').decode()
  self.assertIn('r14_first:\n.incbin "/tmp/a"',out);self.assertIn('r14_steady:\n.incbin "/tmp/b"',out)
  self.assertIn('r14_source_lfo:\n.incbin "/tmp/c"',out);self.assertIn('r7_first:',out)
 def test_derived_assets_compile(self):
  import sys
  sys.path.insert(0,str(route.ROOT/'srwf-recovery/private/reconstruction-v5'))
  from build_mips import suite
  native=route.ROOT/'srwf-recovery/private/native-entry-reconstruction/src'
  with tempfile.TemporaryDirectory() as tmp:
   t=pathlib.Path(tmp);(t/'assets.c').write_bytes(d.derive_assets(self.base['assets.c'],self.plan,self.cid))
   incs=[native,*suite.INCLUDES]
   subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',*[f'-I{x}'for x in incs],'-c',str(t/'assets.c'),'-o',str(t/'assets.o')],check=True,capture_output=True,text=True)
 def test_source_hash_guard(self):
  b=bytearray(self.base['profile-14.c']);b[0]^=1
  with self.assertRaisesRegex(ValueError,'identity'):d.derive_profile(bytes(b),self.plan)
 def test_derived_profile_actual_c_validation(self):
  root=route.ROOT;tool=route.TOOLS;driver=root/'srwf-code-recovery/driver';incs=[driver,tool/'runtime_profile',tool/'runtime_lfo_bridge',tool/'runtime_lfo',tool/'lfo']
  with tempfile.TemporaryDirectory() as tmp:
   t=pathlib.Path(tmp);(t/'p.c').write_bytes(d.derive_profile(self.base['profile-14.c'],self.plan));(t/'c.c').write_text(C)
   src=[t/'p.c',t/'c.c',tool/'runtime_profile/layer_profile_v2.c',tool/'runtime_lfo_bridge/source_metadata.c',tool/'runtime_lfo/source_pitch.c',tool/'lfo/scsp_lfo.c']
   subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror',*[f'-I{x}' for x in incs],*[str(x)for x in src],'-o',str(t/'test')],check=True,capture_output=True,text=True)
   subprocess.run([str(t/'test')],check=True,capture_output=True,text=True)

if __name__=='__main__':unittest.main(verbosity=2)
