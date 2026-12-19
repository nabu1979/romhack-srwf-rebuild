"""Finite route proposal checks; no emitted SFSC, VAB, runtime or media."""
import copy, json, struct, unittest
import route_plan as r

class RouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans=json.loads((r.CACHE/'shared-plans.json').read_text())
        cls.streams={n:r.notes_wire((r.CACHE/f).read_bytes()) for n,f in [('first','first.sfsc'),('loop','steady.sfsc')]}
    def plan(self,plans=None,streams=None,native=17,samples=17):
        return r.build_plan(plans or self.plans,streams or self.streams,324324,480,native,samples)
    def test_exact_matched_routes(self):
        p=self.plan();self.assertEqual(p['native_pitch'],2048);self.assertEqual(p['stored_rate'],22050)
        self.assertEqual(p['sample_bytes'],171488);self.assertEqual(p['tail_window_ticks_ceil'],2198)
        self.assertEqual([x['gate_frames_nominal'] for x in p['routes']],[195560,100000,107986])
        self.assertEqual([x['derived_native_program'] for x in p['routes']],[17,18,19])
        self.assertEqual([x['wire']['first']['index'] for x in p['routes']],[83,680,1800])
        self.assertEqual([x['wire']['loop']['index'] for x in p['routes']],[5,602,1722])
    def test_source_region_match_not_hardcoded_event_ids(self):
        p=copy.deepcopy(self.plans)
        for side in ('first','loop'):
            for n in p[side]['notes']:
                if n['region_id']==13:n['event_order']+=10000
        # No source-order literals pick the routes; note mapping still binds
        # to exact wire identities. Actual load rejects changed input hash.
        q=self.plan(plans=p)
        self.assertEqual([x['source_event_order'] for x in q['routes']],[10087,10731,12069])
        self.assertEqual([x['wire']['first']['index'] for x in q['routes']],[83,680,1800])
    def test_different_tail_or_note_refused(self):
        p=copy.deepcopy(self.plans)
        e=next(x for x in p['loop']['controls_and_flow'] if x.get('channel')==12 and x.get('tick')==7533)
        e['value']^=1
        streams=copy.deepcopy(self.streams)
        next(x for x in streams['loop']['bends'] if x['channel']==12 and x['tick']==7533)['value']^=1
        with self.assertRaisesRegex(ValueError,'control mismatch'):self.plan(plans=p,streams=streams)
        p=copy.deepcopy(self.plans);next(x for x in p['loop']['notes'] if x['region_id']==13)['duration']+=1
        with self.assertRaisesRegex(ValueError,'note mismatch'):self.plan(plans=p)
    def test_incompatible_tail_rate_refused(self):
        p=copy.deepcopy(self.plans)
        for side in ('first','loop'):p[side]['regions'][13]['adsr']['release']=14
        with self.assertRaisesRegex(ValueError,'unsupported'):self.plan(plans=p)
    def test_wire_duplicate_or_missing_refused(self):
        s=copy.deepcopy(self.streams);n=next(x for x in s['first']['notes'] if x['region']==13);s['first']['notes'].append(n.copy())
        with self.assertRaisesRegex(ValueError,'ambiguous'):self.plan(streams=s)
        s=copy.deepcopy(self.streams);next(x for x in s['loop']['notes'] if x['region']==13)['duration']+=1
        with self.assertRaisesRegex(ValueError,'missing'):self.plan(streams=s)
    def test_caps_and_malformed_wire_refused(self):
        with self.assertRaisesRegex(ValueError,'table limit'):self.plan(native=126)
        b=(r.CACHE/'first.sfsc').read_bytes()
        for bad in (b[:-1],b[:4]+struct.pack('<I',1)+b[8:],b+b'\0'):
            with self.assertRaises(ValueError):r.notes_wire(bad)
    def test_readonly_hash_bound_load(self):
        p=r.load();self.assertEqual(p['sample_bytes'],171488);self.assertEqual(p['source_sha256']['staged.vh'],r.EXPECTED_VH)

if __name__=='__main__':unittest.main(verbosity=2)
