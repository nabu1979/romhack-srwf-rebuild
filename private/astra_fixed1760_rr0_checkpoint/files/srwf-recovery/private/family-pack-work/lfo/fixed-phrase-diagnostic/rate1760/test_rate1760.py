import copy, json, pathlib, subprocess, tempfile, unittest, sys
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
import route1760 as q, route_plan as r, derive_profile as d, vab_stage, test_converter_only

class Rate1760Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.p=q.plan();cls.base=d.load_base()
 def test_exact_nominal_budget_and_ratio(self):
  p=self.p;self.assertEqual(p['native_pitch'],1760);self.assertEqual(p['resample_ratio'],[55,128])
  self.assertEqual([x['stored_frames'] for x in p['routes']],[112164,71103,74534])
  self.assertEqual([x['proposed_adpcm_bytes'] for x in p['routes']],[64112,40656,42608])
  total=95088+p['sample_bytes'];self.assertEqual(total,242464)
  self.assertEqual((243824-total,246688-total),(1360,4224))
 def test_pure_score_rewrite_all_other_bytes_preserved(self):
  for kind,name in [('first','first.sfsc'),('loop','steady.sfsc')]:
   raw=(r.CACHE/name).read_bytes();out,ev=r.rewrite_stream(raw,kind,self.p)
   self.assertEqual(ev['neutralized_bends'],189);old=r.notes_wire(raw);new=r.notes_wire(out)
   self.assertEqual([n['pitch']for n in new['notes']if n['channel']==12],[1760]*3)
   allowed=set()
   for route in self.p['routes']:
    n=next(n for n in old['notes']if n['index']==route['wire'][kind]['index']);allowed.update(range(n['body_offset']+3,n['body_offset']+8))
   for b in old['bends']:
    if b['channel']==12:allowed.update(range(b['body_offset'],b['body_offset']+2))
   self.assertTrue(all(x==y or i in allowed for i,(x,y) in enumerate(zip(raw,out))))
 def test_rate_metadata_and_vab_fake(self):
  import struct
  md=q.metadata(self.base['metadata-14.bin'],self.p)
  for i in range(3):self.assertEqual(struct.unpack_from('<IIHHbBBB',md,272+i*16),(110,181,0x7d00,1760,0,84,78,1))
  fake=[bytes(x['proposed_adpcm_bytes']-16)+bytes([0,1])+bytes(14)for x in self.p['routes']]
  _,vb,z=vab_stage.stage((r.CACHE/'staged.vh').read_bytes(),(r.CACHE/'samples.adpcm').read_bytes(),fake,self.p)
  self.assertEqual((len(vb),z['programs'],z['tones'],z['samples']),(242464,20,23,20))
 def test_existing_c_decoder_metadata_phase_and_gain(self):
  root=r.ROOT;tool=r.TOOLS;driver=root/'srwf-code-recovery/driver'
  with tempfile.TemporaryDirectory()as tmp:
   t=pathlib.Path(tmp);c=test_converter_only.C.replace('2048','1760').replace('128,181','110,181');(t/'check.c').write_text(c)
   src=[driver/'srwf_layer_stream.c',tool/'runtime_profile/layer_profile_v2.c',tool/'runtime_lfo_bridge/source_metadata.c',tool/'runtime_lfo/source_pitch.c',tool/'lfo/scsp_lfo.c',root/'srwf-recovery/private/family-pack-work/build-01/profile-14.c']
   inc=[driver,tool/'runtime_profile',tool/'runtime_lfo_bridge',tool/'runtime_lfo',tool/'lfo']
   subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror',*[f'-I{x}'for x in inc],str(t/'check.c'),*[str(x)for x in src],'-o',str(t/'check')],check=True,capture_output=True,text=True)
   original=root/'srwf-recovery/private/ss-recovered/inputs/ss-f/files/SDDRVS.TSK'
   for k,f in [('first','first.sfsc'),('loop','steady.sfsc')]:
    out,_=r.rewrite_stream((r.CACHE/f).read_bytes(),k,self.p);(t/'s').write_bytes(out)
    subprocess.run([str(t/'check'),str(t/'s'),str(original),k],check=True,capture_output=True,text=True)

if __name__=='__main__':unittest.main(verbosity=2)
