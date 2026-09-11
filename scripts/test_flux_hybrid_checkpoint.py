import unittest,json
from dataclasses import replace
from scripts import flux_hybrid_checkpoint as c


class HybridCheckpointTests(unittest.TestCase):
    def test_after_brake_event_wound_state_restores_exactly(self):
        m=c.hybrid.drive.Model();m=replace(m,mechanical=replace(m.mechanical,winding=c.hybrid.drive.rigid.reel.storage.Winding()));s=c.hybrid.initial(m,speed=.001,gradient=(1.,0.,0.));energy=c.hybrid.accounted(m,s);rows=[dict(time=0.,duty=0.,connected=True,isolated=False,dump=False,clutch_capacity=0.,brake_capacity=1.)]
        for _ in range(100):s=c.hybrid.step(m,s,1e-5,caps=(0.,1.))
        self.assertEqual(s.modes,(2,0));self.assertTrue(s.events);doc=c.pack(m,s,energy,rows);model,state,reference,schedule=c.unpack(c.base.contract.canonical(doc));self.assertEqual(state,s);self.assertEqual(reference,energy);self.assertEqual(schedule,rows)
        self.assertEqual(c.hybrid.step(model,state,1e-5,caps=(0.,1.)),c.hybrid.step(m,s,1e-5,caps=(0.,1.)))
        for fault in ('history','static_velocity','heat','reference','scope'):
            bad=json.loads(c.base.contract.canonical(doc));p=bad['payload']
            if fault=='history':p['state']['events'][-1]['after']=[2,1]
            elif fault=='static_velocity':p['state']['physical'][7]=1.
            elif fault=='heat':p['state']['physical'][-2]=-1.
            elif fault=='reference':p['energy_reference']=True
            else:p['scope']='physical validation'
            bad['sha256']=c.base.contract.digest(p)
            with self.subTest(fault=fault),self.assertRaises(ValueError):c.unpack(c.base.contract.canonical(bad))


if __name__=='__main__':unittest.main()
