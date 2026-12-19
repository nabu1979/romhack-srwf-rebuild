import unittest
from copy import deepcopy
from lifecycle import Lease, Token

class Contract(unittest.TestCase):
    def fresh(self):
        return Lease(known_stopped=True,native_vblank=True,mask=0x205,foreign_spu=(7,11))

    def test_unknown_rejections_are_noops(self):
        for field,value in [('known_stopped',False),('native_vblank',False),('pending',True),('callback6','native'),('mask',0x245),('draining',True)]:
            with self.subTest(field=field):
                x=self.fresh();setattr(x,field,value);before=deepcopy(x)
                self.assertIsNone(x.acquire(x.generation));self.assertEqual(x,before)

    def test_generation_recheck(self):
        x=self.fresh();before=deepcopy(x)
        self.assertIsNone(x.acquire(x.generation-1));self.assertEqual(x,before)

    def test_release_preserves_foreign(self):
        x=self.fresh();t=x.acquire(0);x.own_voices={1,2}
        self.assertTrue(x.release(t));self.assertEqual(x.mask,0x205)
        self.assertEqual(x.foreign_spu,(7,11));self.assertEqual(x.own_voices,set())
        self.assertEqual(x.events,['acquire','return-own-voices','release'])

    def test_native_priority_and_stale_token(self):
        x=self.fresh();t=x.acquire(0)
        self.assertTrue(x.native_change('native',True));before=deepcopy(x)
        self.assertFalse(x.release(t));self.assertFalse(x.begin_commit(t));self.assertEqual(x,before)
        self.assertEqual(x.callback6,'native');self.assertEqual(x.mask,0x245)

    def test_native_waits_for_active_commit(self):
        x=self.fresh();t=x.acquire(0);self.assertTrue(x.begin_commit(t))
        self.assertFalse(x.native_change('native',True));self.assertTrue(x.draining)
        self.assertFalse(x.begin_commit(t));self.assertEqual(x.callback6,'owned')
        self.assertTrue(x.finish_commit(t));self.assertTrue(x.native_change('native',True))
        self.assertEqual(x.events,['acquire','return-own-voices','release','native'])

    def test_no_reacquire_without_new_provenance(self):
        x=self.fresh();t=x.acquire(0);x.release(t);before=deepcopy(x)
        self.assertIsNone(x.acquire(x.generation));self.assertEqual(x,before)

    def test_generation_never_reuses_token(self):
        x=self.fresh();a=x.acquire(0);x.release(a);x.known_stopped=True
        b=x.acquire(x.generation);self.assertNotEqual(a,b)
        self.assertFalse(x.release(a));self.assertTrue(x.release(b))

    def test_unowned_native_preserves_other_mask_bits(self):
        x=self.fresh();self.assertTrue(x.native_change('native',True));self.assertEqual(x.mask,0x245)
        self.assertTrue(x.native_change(None,False));self.assertEqual(x.mask,0x205)

if __name__=='__main__':unittest.main(verbosity=2)
