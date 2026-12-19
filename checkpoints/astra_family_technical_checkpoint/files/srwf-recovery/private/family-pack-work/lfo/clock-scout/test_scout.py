"""Finite tests of generated code, NOT timing/audio/real-machine qualification."""
from pathlib import Path
import contextlib, hashlib, json, random, struct, unittest
from scout_fixture import *
from test_psf_resident_loader import Machine

class ScoutTests(unittest.TestCase):
    def fresh(self):
        q=ScoutFixture();self.assertTrue(q.acquire());q.trace.clear();q.read_index=0;return q
    def assert_inert(self,q):
        old=(q.hardware_events()[:],q.bytes(q.state,STATE_BYTES))
        q.callback_direct();self.assertEqual(old,(q.hardware_events(),q.bytes(q.state,STATE_BYTES)))
    def test_00_nominal_priority_and_endpoint(self):
        q=self.fresh();q.foreign_costs={0:20,2:30,3:40}
        q.mark_events[q.sy['prospective_scout_endpoint']]=lambda q:q.advance(15)
        q.mark_events[q.sy['end_m0']]=lambda q:q.advance(7)
        q.advance(TARGET);q.dispatch(13)
        self.assertEqual(q.callback_order,[0,2,3,6]);self.assertEqual(q.field('entry_max'),90)
        self.assertEqual(q.field('endpoint_max'),105);self.assertEqual(q.field('duration_max'),22)
        self.assertEqual(q.field('post_max'),7);self.assertEqual(q.field('endpoint_over96'),1)
        self.assertEqual(q.field('entry_over96'),0);self.assertEqual(q.callback_preservations,1)
        self.assertEqual(q.field('rearms'),1);self.assertEqual(q.mode,RUN_MODE)
        # Original dispatcher owns acknowledgement; scout does not ACK continuing rearm.
        ownacks=[x for x in q.trace if x[0]=='istat'and q.base<=x[-1]<q.state]
        self.assertEqual(ownacks,[])
    def test_01_arrival_during_native_callback(self):
        q=self.fresh();q.advance(TARGET-48);q.foreign_costs={0:96};q.dispatch(1)
        self.assertEqual(q.callback_order,[0,6]);self.assertEqual(q.field('entry_max'),48)
    def test_02_96_statistic_not_quality_limit(self):
        for delay in(0,95,96,97,TARGET-1,TARGET):
            with self.subTest(delay=delay):
                q=self.fresh();q.advance(TARGET+delay);q.dispatch()
                self.assertEqual(q.field('endpoint_max'),delay)
                self.assertEqual(q.field('endpoint_over96'),int(delay>96))
                self.assertEqual(q.field('active'),int(delay<TARGET))
                if delay==TARGET:self.assertEqual(q.field('fault'),FAULT['HALF_PERIOD_DELAY']);self.assert_inert(q)
    def test_03_overflow_at_each_bracket_read(self):
        for i in range(9):
            with self.subTest(read_index=i):
                q=self.fresh();q.advance(TARGET)
                q.read_events[i]=lambda q:q.advance(65536)
                q.dispatch();self.assertEqual(q.field('active'),0)
                self.assertEqual(q.field('fault'),FAULT['OVERFLOW'])
                self.assertEqual(q.field('overflow_count'),1);self.assert_inert(q)
        q=self.fresh();q.advance(TARGET)
        q.mark_events[q.sy['rearm_prepare']]=lambda q:q.advance(65536)
        q.dispatch();self.assertEqual(q.field('fault'),FAULT['OVERFLOW'])
        self.assertEqual(q.field('overflow_count'),1);self.assert_inert(q)
    def test_04_mode_mismatch_early_exit(self):
        # MODE0 mismatches must not consume another timer register. MODE1
        # mismatches also stop without teardown writes to unknown configuration.
        for i in(0,2,3,5,6,8,9):
            with self.subTest(read_index=i):
                q=self.fresh();q.advance(TARGET)
                q.read_events[i]=lambda q:setattr(q,'mode',0x258)
                q.dispatch();self.assertEqual(q.field('active'),0)
                self.assertEqual(q.field('fault'),FAULT['CONFIG_LOST']);self.assertEqual(q.field('lost'),1)
                self.assertEqual(q.read_index,i+1)
                timerwrites=[r for r in q.trace if r[0]=='timer_write']
                self.assertEqual(len(timerwrites),int(i==9)) # only prior own halt is allowed
                q.trace.clear();q.stop();self.assertEqual(q.hardware_events(),[]);self.assert_inert(q)
    def test_05_target_flags_entry_only(self):
        q=self.fresh();q.advance(TARGET);q.flags=0;q.dispatch()
        self.assertEqual(q.field('fault'),FAULT['NO_TARGET'])
        # Target arriving after MODE0 but before COUNT is witnessed by MODE1.
        q=self.fresh();q.advance(TARGET-1);q.istat|=64
        q.read_events[1]=lambda q:q.advance(1);q.callback_direct()
        self.assertEqual(q.field('active'),1);self.assertEqual(q.field('services'),1)
        # Target arriving only after COUNT cannot legitimise that early COUNT.
        q=self.fresh();q.advance(TARGET-1);q.istat|=64
        q.read_events[2]=lambda q:q.advance(1);q.callback_direct()
        self.assertEqual(q.field('fault'),FAULT['EARLY'])
    def test_06_any_number_of_wraps_rejected(self):
        for n in(1,2,9):
            q=self.fresh();q.advance(n*65536+TARGET+7);q.dispatch()
            self.assertEqual(q.field('fault'),FAULT['OVERFLOW']);self.assertEqual(q.field('services'),0)
    def test_07_acquisition_conflicts_no_destructive_reads(self):
        mutations=[('callback',lambda q:q.put(CALLBACK,0x80012340)),
                   ('imask',lambda q:setattr(q,'imask',q.imask|64)),
                   ('softmask',lambda q:q.put(SOFTMASK,q.get(SOFTMASK)|64)),
                   ('pending',lambda q:setattr(q,'istat',64)),
                   ('init',lambda q:q.put(INIT,0,1)),
                   ('soundmode',lambda q:q.put(0x8012d54c,0,1))]
        mutations += [(hex(addr),lambda q,addr=addr:q.put(addr,0x80012340))for addr,_ in PROVENANCE]
        for why,fn in mutations:
            with self.subTest(why=why):
                q=ScoutFixture();fn(q);q.trace.clear();self.assertFalse(q.acquire())
                self.assertEqual(q.hardware_events(),[]);self.assertEqual(q.read_index,0)
                self.assertEqual(q.field('attempted'),1)
    def test_08_registration_failure_before_timer(self):
        q=ScoutFixture();q.reject_registration=True;q.trace.clear();self.assertFalse(q.acquire())
        self.assertEqual(q.hardware_events(),[]);self.assertEqual(q.read_index,0)
        self.assertEqual(q.field('fault'),FAULT['REGISTRATION'])
    def test_09_foreign_callback_or_provenance_loss(self):
        mut=[('callback',lambda q:q.put(CALLBACK,0x80012340))]
        mut += [(hex(addr),lambda q,addr=addr:q.put(addr,0x80012340))for addr,_ in PROVENANCE]
        mut += [('init',lambda q:q.put(INIT,0,1)),('mask',lambda q:setattr(q,'imask',q.imask&~64))]
        for method in('callback','stop'):
            for why,fn in mut:
                with self.subTest(method=method,why=why):
                    q=self.fresh();fn(q);q.istat|=64;q.mode=0x258;q.trace.clear()
                    if method=='callback':q.callback_direct()
                    else:q.stop()
                    self.assertEqual(q.hardware_events(),[]);self.assertEqual(q.read_index,0)
                    self.assertEqual(q.field('active'),0);self.assertEqual(q.field('lost'),1)
                    self.assertEqual(q.mode,0x258);self.assertEqual(q.istat&64,64);self.assert_inert(q)
    def test_10_config_loss_no_teardown(self):
        q=self.fresh();q.mode=0x258;q.istat|=64;q.stop()
        self.assertEqual(q.field('lost'),1);self.assertEqual(q.mode,0x258)
        self.assertEqual(q.istat&64,64);self.assertEqual(q.hardware_events(),[])
    def test_11_terminal_pending_and_foreign_state(self):
        q=self.fresh();q.istat=64|8;before={i:q.get(TABLE+4*i)for i in FOREIGN}
        q.stop();self.assertEqual(q.mode,PREP_MODE);self.assertEqual(q.istat,8)
        self.assertEqual(q.imask,13);self.assertEqual(q.get(SOFTMASK,2),13)
        self.assertEqual(q.field('cleaned'),1);self.assertEqual(q.get(CALLBACK),0)
        self.assertEqual(before,{i:q.get(TABLE+4*i)for i in FOREIGN})
        q.trace.clear();q.stop();self.assertEqual(q.hardware_events(),[])
        self.assertFalse(q.acquire());self.assertEqual(q.hardware_events(),[]);self.assert_inert(q)
    def test_12_masked_stop_defers_bios_cleanup(self):
        q=self.fresh();q.native_calls.clear();q.stop(enabled=False)
        self.assertEqual(q.native_calls,[]);self.assertEqual(q.get(CALLBACK),q.sy['callback'])
        self.assertEqual(q.field('cleanup_pending'),1);self.assertEqual(q.mode,PREP_MODE)
        self.assert_inert(q);q.stop(enabled=True)
        self.assertEqual(q.field('cleaned'),1);self.assertEqual(q.get(CALLBACK),0)
    def test_13_budget_branch_and_rearm_drift(self):
        q=self.fresh()
        for i in range(8):
            q.advance(TARGET+11);q.dispatch();self.assertEqual(q.count,0)
        self.assertEqual(q.now,8*(TARGET+11));self.assertEqual(q.field('services'),8)
        # Inject an authored aggregate at budget-1 to exercise the finite terminal
        # branch without presenting instruction execution as a real duration.
        q.setfield('services',SERVICE_LIMIT-1);q.advance(TARGET);q.dispatch()
        self.assertEqual(q.field('fault'),FAULT['BUDGET']);self.assertEqual(q.field('services'),SERVICE_LIMIT)
        self.assertEqual(q.field('active'),0);self.assertEqual(q.get(CALLBACK),q.sy['callback'])
        self.assert_inert(q);q.advance(10*65536);self.assertEqual(q.istat&64,0)
    def test_14_halt_blocks_flags_clear_start_race(self):
        q=self.fresh();q.advance(TARGET)
        q.mark_events[q.sy['rearm_start']]=lambda q:q.advance(9*65536)
        q.dispatch();self.assertEqual(q.field('active'),1);self.assertEqual(q.flags,0)
        self.assertEqual(q.count,0);self.assertEqual(q.mode,RUN_MODE)
    def test_15_initial_stale_flags_discarded_only_after_owned_halt(self):
        q=ScoutFixture();q.flags=0x1800;self.assertTrue(q.acquire())
        self.assertEqual(q.flags,0);q.advance(TARGET);q.dispatch();self.assertEqual(q.field('active'),1)
    def test_16_generation_loss(self):
        q=self.fresh();q.setfield('callback_generation',99);q.callback_direct()
        self.assertEqual(q.field('fault'),FAULT['OWNER_LOST']);self.assertEqual(q.hardware_events(),[])
    def test_17_native_first_wrapper_preserves_outputs(self):
        q=ScoutFixture();q.irq=1;q.call('start_wrapper',align=0)
        self.assertEqual(q.native_calls.count(('native_audio_init_stub',0x800fa8b8)),1)
        self.assertEqual(q.r[2],0x1234);self.assertEqual((q.hi,q.lo),(0x12345678,0x87654321))
        self.assertEqual(q.field('active'),1)
    def test_18_all_guard_replays_and_abi(self):
        for name,h in ScoutFixture().guard_hooks.items():
            for targeted in(False,True):
                for internal in(False,True):
                    for enabled in(False,True):
                        with self.subTest(name=name,targeted=targeted,internal=internal,enabled=enabled):
                            q=self.fresh();q.setfield('internal',int(internal));q.irq=int(enabled)
                            r=[random.Random(711+i).getrandbits(32)for i in range(32)];r[0]=0
                            r[29]=0x807ff000;r[31]=0x80002000
                            r[4]=6 if name=='registrar_guard'and targeted else(0xf2000002 if targeted else 1)
                            r[2]=0 if targeted else 1;q.r=r[:];q.hi=123;q.lo=456
                            pc=h['pc'];w0,w1=h['words'];base=Machine({pc:w0,pc+4:w1},pc,r)
                            base.hi=123;base.lo=456
                            for at in range(r[29]-64,r[29]+64,4):base.put(at,0)
                            base.step();base.step();ends={base.pc}
                            q.pc=q.sy[name];q.next_pc=q.pc+4;q.pending_load=None;q.native_calls.clear()
                            for _ in range(8000):
                                if q.pc in ends and q.r[29]==base.r[29]:break
                                if q.pc in q.hooks:q.hooks[q.pc](q)
                                elif q.pc in(0x8010f68c,0x8010f69c):
                                    old=q.irq;q.irq=int(q.pc==0x8010f69c);q.stub_return(old if not q.irq else 0)
                                else:q.step()
                            else:self.fail('unbounded guard')
                            self.assertEqual(q.r,base.r);self.assertEqual((q.hi,q.lo),(123,456))
                            self.assertFalse(q.load_hazards);self.assertEqual(q.irq,int(enabled))
                            should_stop=not internal and(targeted or name in('sound_stop_guard','reset_all_guard','shutdown_guard','native_init_guard','native_suspend_guard'))
                            self.assertEqual(q.field('active'),int(not should_stop))
                            if should_stop:self.assertEqual(q.mode,PREP_MODE)
                            if not enabled:self.assertEqual(q.native_calls,[])
    def test_19_failed_exclusion_is_ram_only(self):
        q=self.fresh();q.hooks[q.scout_meta['enter_critical']]=lambda q:q.stub_return(0)
        q.stop();self.assertEqual(q.field('active'),0);self.assertEqual(q.field('lost'),1)
        self.assertEqual(q.hardware_events(),[])
    def test_20_immediate_recheck_and_postconditions(self):
        q=ScoutFixture()
        q.mark_events[q.sy['arm_recheck_gate']]=lambda q:setattr(q,'istat',64)
        self.assertFalse(q.acquire());self.assertEqual(q.hardware_events(),[]);self.assertEqual(q.read_index,0)
        for which in('callback','foreign_softmask','foreign_hardware_mask'):
            q=ScoutFixture()
            def damage(q):
                # Explicit foreign test mutation, not an executed scout store.
                # Bypass only the override for this injection; never relax its
                # production instruction write allowlist.
                if which=='callback':VM.put(q,CALLBACK,0x80012340)
                elif which=='foreign_softmask':VM.put(q,SOFTMASK,q.get(SOFTMASK)^256)
                else:q.imask^=256
            q.mark_events[q.sy['arm_registration_post']]=damage
            self.assertFalse(q.acquire());self.assertEqual(q.field('fault'),FAULT['REGISTRATION'])
            self.assertEqual(q.read_index,0)
            self.assertFalse([r for r in q.trace if r[0]=='timer_write'])
    def test_21_multiple_stack_alignments_and_gprs(self):
        for seed in range(4):
            for align in(0,4):
                q=self.fresh();q.r=[random.Random(seed*32+i).getrandbits(32)for i in range(32)];q.r[0]=0
                q.hi=0xa0123456;q.lo=0xb9876543;q.advance(TARGET);q.irq=0
                q.call('callback',align=align)
                self.assertEqual((q.r,q.hi,q.lo),q.callback_snapshot)
                self.assertFalse(q.load_hazards);self.assertEqual(q.irq,0)
    def test_22_runtime_code_fingerprint_rejection(self):
        q=ScoutFixture();q.put(0x80102e58,0);q.trace.clear()
        self.assertFalse(q.acquire());self.assertEqual(q.read_index,0);self.assertEqual(q.hardware_events(),[])

def main():
    p=Path(__file__).resolve().parent
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ScoutTests)
    with (p/'test-scout.log').open('w')as log,contextlib.redirect_stdout(log):
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    report=dict(status='PASS_SYNTHETIC_GENERATED_MIPS_ORIGINAL_NATIVE'if result.wasSuccessful()else'FAIL',
        unittest_groups=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        actual_original_registrar_dispatcher=True,generated_callback_and_guards=True,
        fixture_instances=ScoutFixture.created,
        generated_code_sha256=hashlib.sha256(inputs()[3]).hexdigest(),
        source_sha256={n:hashlib.sha256((p/n).read_bytes()).hexdigest()for n in('scout_codegen.py','scout_fixture.py','test_scout.py','build_scout.py')},
        native_priority=[0,2,3,6],service_budget=SERVICE_LIMIT,run_mode=RUN_MODE,halt_mode=PREP_MODE,target=TARGET,
        limits=['Synthetic timer/status/BIOS/foreign bodies; no actual elapsed time.',
                'Declared fake ticks are independent of instruction counts.',
                'Budget terminal branch uses authored counter injection, not65536 actual services.',
                'No media, GUI, audio, actual pitch-store endpoint, phase or WCET qualification.'])
    (p/'test-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    if not result.wasSuccessful():raise SystemExit(1)

if __name__=='__main__':main()
