import unittest,json
from scripts.run_flux_arrest_reference import initial
from scripts import flux_continuation_contract as checkpoint


class HybridContinuationTests(unittest.TestCase):
    def test_after_internal_event_exact_next_interval_and_corruption(self):
        m,s=initial();rows=[dict(time=0.,duty=0.,clutch_capacity=0.,brake_capacity=150.,connected=True,isolated=False,dump=False)]
        doc=checkpoint.pack(m,s,checkpoint.hybrid.implicit.h.accounted(m,s),rows);contract=checkpoint.base.base.base.contract;after,_=checkpoint.advance(contract.canonical(doc),2e-6);state=checkpoint.unpack(contract.canonical(after))[1];self.assertEqual(state.modes,(2,0));self.assertTrue(state.events)
        a,_=checkpoint.advance(contract.canonical(after),1e-6);b,_=checkpoint.advance(contract.canonical(after),1e-6);self.assertEqual(a,b)
        bad=json.loads(contract.canonical(after));bad['payload']['event_tolerance']=True;bad['sha256']=contract.digest(bad['payload'])
        with self.assertRaises(ValueError):checkpoint.unpack(contract.canonical(bad))


if __name__=='__main__':unittest.main()
