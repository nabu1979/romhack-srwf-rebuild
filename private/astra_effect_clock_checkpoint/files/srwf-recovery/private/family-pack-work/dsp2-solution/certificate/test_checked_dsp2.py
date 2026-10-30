"""Private input-driven rejection, optimized-Python and reproducibility tests."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import checked_dsp2 as c
from layer_score import encode


class CertificateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=c.ROOT/'srwf-recovery/private/ss31-reference-recovery/srwf-work/private/inputs/ss-f/files'
        cls.cache=c.ROOT/'srwf-recovery/private/reconstruction-v5/canonical-candidate-v3/cache/record-10'
        cls.raw=(cls.inputs/'BGM.BIN').read_bytes();cls.driver=(cls.inputs/'SDDRVS.TSK').read_bytes()
        cls.source=c.parse_record(cls.raw,cls.driver,10)
        cls.plans=json.loads((cls.cache/'shared-plans.json').read_text())
        cls.rows=c._profile_rows(cls.source,cls.plans)
        cls.artifacts={n:(cls.cache/n).read_bytes() for n in ('first.sfsc','steady.sfsc','first.groups','steady.groups','profile.c')}
        cls.kw=dict(policy=c.POLICY,contract=c.default_contract(),plans=cls.plans,profile_rows=cls.rows,artifacts=cls.artifacts)
        cls.good=c.certify(cls.raw,cls.driver,10,**cls.kw)

    def fixture(self):
        return copy.deepcopy(self.kw)

    def rejects(self, *, raw=None, driver=None, **kwargs):
        with self.assertRaises(ValueError):
            c.certify(self.raw if raw is None else raw,self.driver if driver is None else driver,10,**kwargs)

    def test_valid_recomputes(self):
        self.assertEqual(c.verify_certificate(self.good,self.raw,self.driver,10,**self.kw),self.good)
        self.assertEqual(self.good['bound']['maximum_mixs2_absolute_bound'],672)
        self.assertEqual(self.good['bound']['maxima_by_first_then_five_steady'],[672,544,544,544,544,544])
        self.assertEqual(self.good['bound']['loop']['maximum_gate_release_2jitter_samples'],190908)
        self.assertEqual(self.good['max_native_voice_volume'],3647)
        self.assertEqual([i for i,e in enumerate(self.good['entries']) if e['active']],[11,16,17])
        self.assertEqual([(e['minimum_tl'],e['expected_pan']) for e in self.good['entries'] if e['active']],[(149,0),(171,31),(171,15)])

    def test_explicit_policy_required(self):
        for policy in (None,'legacy','unknown',1,True):
            kw=self.fixture();kw['policy']=policy;self.rejects(**kw)

    def test_source_bgm_mutation(self):
        raw=bytearray(self.raw);raw[100]^=1;self.rejects(raw=bytes(raw),**self.kw)

    def test_source_driver_mutation(self):
        raw=bytearray(self.driver);raw[100]^=1;self.rejects(driver=bytes(raw),**self.kw)

    def test_dsp_program_and_coefficient_mutation(self):
        for offset in (0x140+26*8,0x40+14*2):
            exb=bytearray(self.source['effects']);exb[offset]^=1
            with self.assertRaises(ValueError):c.check_program(bytes(exb))

    def test_contract_mutations(self):
        mutations=dict(mixer_bank=2,return2_level=6,return2_pan=31,
            sequence_volume_max=129,bus2_input_scope='BGM_and_SFX',
            order='independent_note_before_CC',endpoint_error_samples=4411,
            bounded_dispatches='note_on_and_KOFF_only',
            clock_domain='target_physical_SPU_samples',
            external_mixer_program_bank_tempo_volume_changes=True,missed_koff=True,
            unbounded_pause=True)
        for field,value in mutations.items():
            with self.subTest(field=field):
                kw=self.fixture();kw['contract'][field]=value;self.rejects(**kw)

    def test_program_control_order_mutation(self):
        kw=self.fixture();kw['plans']['first']['controls_and_flow'][17]['value']=9;self.rejects(**kw)

    def test_note_order_mutation(self):
        kw=self.fixture();kw['plans']['first']['notes'][0]['event_order']-=1;self.rejects(**kw)

    def test_loop_state_mutation(self):
        kw=self.fixture();kw['plans']['loop']['controls_and_flow'][0]['tick']+=1;self.rejects(**kw)

    def test_missing_koff_mutation(self):
        kw=self.fixture();kw['plans']['first']['notes'][0]['duration']=0x7fffff;self.rejects(**kw)

    def test_profile_pan_minimum_tl_and_program_mutation(self):
        for field in (0,4,5):
            kw=self.fixture();kw['profile_rows'][11][field]+=1;self.rejects(**kw)

    def test_region_map_mutation(self):
        kw=self.fixture();kw['plans']['first']['regions'][11]['source_region_id']=12;self.rejects(**kw)

    def test_profile_actual_velocity_table_mutation(self):
        kw=self.fixture();data=kw['artifacts']['profile.c'];at=data.index(b' = {',data.index(b'static const uint8_t velocity['))+4
        self.assertEqual(data[at:at+2],b'{1')
        kw['artifacts']['profile.c']=data[:at+1]+b'2'+data[at+2:];self.rejects(**kw)

    def test_profile_actual_bend_ranges_mutation(self):
        kw=self.fixture();data=kw['artifacts']['profile.c'];at=data.index(b' = {',data.index(b'static const uint8_t ranges['))+4
        kw['artifacts']['profile.c']=data[:at]+b'0'+data[at+1:];self.rejects(**kw)

    def test_profile_actual_pointer_and_macro_mutations(self):
        for old,new in ((b'{regions,keys,bends,velocity,ranges,',b'{regions,keys,bends,other_velocity,ranges,'),
                        (b'#include',b'#define velocity other_velocity\n#include')):
            kw=self.fixture();kw['artifacts']['profile.c']=kw['artifacts']['profile.c'].replace(old,new,1);self.rejects(**kw)

    def test_actual_stream_total_order_mutation(self):
        kw=self.fixture()
        profile=dict(program_count=len(self.source['bank']['instruments']),sample_count=len(self.plans['first']['samples']),regions=[dict(program=r['source_program'],sample=r['sample_id']) for r in self.plans['first']['regions']])
        header,rows=c.decode(kw['artifacts']['first.sfsc'],profile=profile)
        pair=next(i for i in range(len(rows)-1) if rows[i]['tick']==rows[i+1]['tick'] and rows[i]!=rows[i+1])
        rows[pair],rows[pair+1]=rows[pair+1],rows[pair]
        kw['artifacts']['first.sfsc']=encode(rows,profile=profile,**header);self.rejects(**kw)

    def test_actual_stream_loop_mutation(self):
        kw=self.fixture();data=bytearray(kw['artifacts']['steady.sfsc']);data[12]^=1
        kw['artifacts']['steady.sfsc']=bytes(data);self.rejects(**kw)

    def test_actual_group_mutation(self):
        kw=self.fixture();data=bytearray(kw['artifacts']['first.groups']);data[0]^=1
        kw['artifacts']['first.groups']=bytes(data);self.rejects(**kw)

    def test_rehashed_certificate_cannot_emit(self):
        for field,value in [('minimum_tl',0),('expected_pan',31),('left_q16',c.MAX_Q16+1)]:
            with self.subTest(field=field):
                report=copy.deepcopy(self.good);report['entries'][11][field]=value
                report['certificate_sha256']=c.identity({k:v for k,v in report.items() if k!='certificate_sha256'})
                with self.assertRaises(ValueError):c.emit_c(report,self.raw,self.driver,10,**self.kw)

    def test_claimed_success_cannot_verify(self):
        report=copy.deepcopy(self.good);report['pass']=True
        with self.assertRaises(ValueError):c.verify_certificate(report,self.raw,self.driver,10,**self.kw)

    def test_saturation_exact_boundaries_and_signs(self):
        self.assertFalse(c.exact_transfer(-723)[1]);self.assertFalse(c.exact_transfer(723)[1])
        self.assertTrue(c.exact_transfer(-724)[1]);self.assertTrue(c.exact_transfer(724)[1])
        self.assertEqual(c.exact_transfer(0)[0],0)
        self.assertEqual(c.exact_transfer(-524288)[0],-15725)
        self.assertEqual(c.exact_transfer(524287)[0],15724)
        with self.assertRaises(ValueError):c.exact_transfer(524288)
        with self.assertRaises(ValueError):c.exact_transfer(True)

    def test_headroom_rejects_without_clamping(self):
        routes={rid:c.decode_layer(self.source['tone'][r['region_offset']:r['region_offset']+32]) for rid,r in enumerate(self.plans['first']['regions'])}
        bound=copy.deepcopy(self.good['bound']);bound['region_note_bounds']['11'][0][2]=0
        _,gain=c.check_program(self.source['effects'])
        with self.assertRaises(ValueError):c.generate_entries(self.plans,routes,{11,16,17},gain,bound)

    def test_sparse_bound_matches_dense_probe_all_jitters(self):
        expected=json.loads((c.HERE.parent/'interval-bound-results.json').read_text())['results']
        routes={rid:c.decode_layer(self.source['tone'][r['region_offset']:r['region_offset']+32]) for rid,r in enumerate(self.plans['first']['regions'])}
        for row in expected:
            result=c.interval_bound(self.source,self.plans,routes,{11,16,17},jitter=row['endpoint_error_samples'])
            self.assertEqual(result['maximum_mixs2_absolute_bound'],row['maximum_mixs2_absolute_bound'])
            self.assertEqual(result['maxima_by_first_then_five_steady'],row['maxima_by_first_then_five_steady'])
            self.assertEqual(result['region_note_bounds'],row['region_note_bounds'])

    def test_deterministic_relocated_inputs_and_optimized_cli(self):
        with tempfile.TemporaryDirectory(prefix='dsp2-private-') as td:
            base=Path(td)/'private';base.mkdir()
            inp=base/'relocated-inputs';inp.mkdir();cache=base/'renamed-cache';cache.mkdir()
            (inp/'renamed-bgm').write_bytes(self.raw);(inp/'renamed-driver').write_bytes(self.driver)
            (cache/'shared-plans.json').write_text(json.dumps(self.plans))
            for name,data in self.artifacts.items():(cache/name).write_bytes(data)
            contract=base/'conditions.json';contract.write_text(json.dumps(c.default_contract()))
            outputs=[]
            for index,opt in enumerate(([],['-O'])):
                out=base/f'generated-{index}'
                cmd=[sys.executable,*opt,str(c.HERE/'checked_dsp2.py'),'--bgm',str(inp/'renamed-bgm'),'--driver',str(inp/'renamed-driver'),'--record','10','--cache',str(cache),'--contract',str(contract),'--policy',c.POLICY,'--output',str(out)]
                result=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                outputs.append(((out/'certificate.json').read_bytes(),(out/'effect-sidecar.c').read_bytes()))
            self.assertEqual(outputs[0],outputs[1])
            self.assertEqual(json.loads(outputs[0][0]),self.good)


if __name__=='__main__':
    unittest.main(verbosity=2)
