import unittest,json
from scripts import flux_interval_checkpoint as checkpoint
from scripts.run_supported_flux_reference import fixture


class IntervalCheckpointTests(unittest.TestCase):
    def test_connected_clutch_schedule_restores_and_continues(self):
        m,s=fixture(4);rows=[dict(time=0.,duty=-.1,clutch_capacity=1000.,brake_capacity=0.,connected=True,isolated=False,dump=False)]
        doc=checkpoint.pack(m,s,checkpoint.solver.h.accounted(m,s),rows);result,_=checkpoint.advance(checkpoint.base.base.contract.canonical(doc),.0001);model,state,_,commands,_=checkpoint.unpack(checkpoint.base.base.contract.canonical(result));self.assertEqual(state.modes,(0,2));self.assertEqual(commands,rows);self.assertEqual(model,m)

    def test_exact_next_interval_and_scheduled_switch_boundary(self):
        m,s=fixture(4);rows=[dict(time=0.,duty=.1,clutch_capacity=0.,brake_capacity=150.,connected=True,isolated=False,dump=False),dict(time=.0002,duty=0.,clutch_capacity=0.,brake_capacity=100.,connected=False,isolated=True,dump=False)]
        doc=checkpoint.pack(m,s,checkpoint.solver.h.accounted(m,s),rows);text=checkpoint.base.base.contract.canonical(doc)
        a,_=checkpoint.advance(text,.0001);b,_=checkpoint.advance(text,.0001);self.assertEqual(a,b)
        with self.assertRaises(ValueError):checkpoint.advance(text,.0003)
        bad=json.loads(text);bad['payload']['numerics']['tolerance']=True;bad['sha256']=checkpoint.base.base.contract.digest(bad['payload'])
        with self.assertRaises(ValueError):checkpoint.unpack(checkpoint.base.base.contract.canonical(bad))


if __name__=='__main__':unittest.main()
