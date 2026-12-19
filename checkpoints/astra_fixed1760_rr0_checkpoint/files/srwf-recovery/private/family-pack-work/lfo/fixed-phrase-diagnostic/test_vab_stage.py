import copy, unittest, struct
import route_plan as route
import vab_stage

class VabStageTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.vh=(route.CACHE/'staged.vh').read_bytes();cls.vb=(route.CACHE/'samples.adpcm').read_bytes();cls.plan=route.load()
  # Zero-coded fake one-shots are test data, NOT candidate audio.
  cls.clips=[bytes(x['proposed_adpcm_bytes']-16)+bytes([0,1])+bytes(14) for x in cls.plan['routes']]
 def test_layout_retains_original_and_maps_distinct_programs(self):
  vh,vb,r=vab_stage.stage(self.vh,self.vb,self.clips,self.plan)
  self.assertEqual((r['programs'],r['tones'],r['samples'],r['vb_bytes'],r['vh_bytes']),(20,23,20,266576,12832))
  self.assertEqual(vb[:len(self.vb)],self.vb);self.assertEqual(vh[2080:2080+17*512],self.vh[2080:2080+17*512])
  for i in range(3):
   tone=vh[2080+(17+i)*512:2080+(17+i)*512+32]
   self.assertEqual((tone[6],tone[7]),(78,78));self.assertEqual(struct.unpack_from('<4H',tone,16),(0xcff,0x5fec,17+i,18+i))
   self.assertEqual(struct.unpack_from('<H',vh,len(vh)-512+2*(18+i))[0]*8,len(self.clips[i]))
 def test_rejects_baseline_clips_and_binding(self):
  bad=bytearray(self.vb);bad[0]^=1
  with self.assertRaisesRegex(ValueError,'identity'):vab_stage.stage(self.vh,bytes(bad),self.clips,self.plan)
  clips=list(self.clips);clips[0]=clips[0][:-16]
  with self.assertRaisesRegex(ValueError,'length'):vab_stage.stage(self.vh,self.vb,clips,self.plan)
  clips=list(self.clips);v=bytearray(clips[1]);v[1]=3;clips[1]=bytes(v)
  with self.assertRaisesRegex(ValueError,'loop/end'):vab_stage.stage(self.vh,self.vb,clips,self.plan)
  p=copy.deepcopy(self.plan);p['routes'][0]['derived_native_program']=15
  with self.assertRaisesRegex(ValueError,'binding'):vab_stage.stage(self.vh,self.vb,self.clips,p)
 def test_terminal_must_be_silent(self):
  clips=list(self.clips);v=bytearray(clips[0]);v[-1]=1;clips[0]=bytes(v)
  with self.assertRaisesRegex(ValueError,'boundary'):vab_stage.stage(self.vh,self.vb,clips,self.plan)

if __name__=='__main__':unittest.main(verbosity=2)
