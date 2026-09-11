import unittest
from dataclasses import replace
import numpy as np
from scripts import flux_split_drive as split,flux_hybrid_checkpoint as checkpoint


class ReceiverJoinTests(unittest.TestCase):
    def model(self):
        m=split.Model()
        return replace(m,mechanical=replace(m.mechanical,gravity=(0.,-9.81,0.),winding=split.rigid.reel.storage.Winding()),environment=split.rigid.environment_port.Environment(anchor=(1.01,0.,0.),stiffness=1000.,damping=10.))

    def test_locked_limit_with_gravity_and_receiver(self):
        m=self.model();a=split.rigid.initial(m,speed=.1);b=split.initial(m,speed=.1);size=14+6*m.mechanical.cells;r=split.rigid.reel.geometry(m.mechanical,b[6])['radius'];b[size+2]=b[7]/r
        da,ra=split.rigid.evaluate(m,a,.1);db,rb=split.evaluate(m,b,.1,(100.,0.))
        np.testing.assert_allclose(da[:size],db[:size],atol=1e-11,rtol=0.);self.assertEqual(da[-1],db[-1]);self.assertAlmostEqual(ra['energy'],rb['energy'],places=9)

    def test_receiver_force_heat_and_complete_power(self):
        m=self.model();rng=np.random.default_rng(81)
        for driver in (split,split.rigid):
            for _ in range(10):
                y=driver.initial(m,speed=.1);y[8:14]+=rng.normal(0,.01,6);size=14+6*m.mechanical.cells
                # Positive ledger origins allow a centered derivative without invalid negative heats.
                y[size:]=.1;y[size+(4 if driver is split else 3)]=50.;y[size+(5 if driver is split else 4)]=50.
                dy,row=driver.evaluate(m,y,.1);eps=1e-6
                before=driver.evaluate(m,y-eps*dy,.1)[1]['accounted'];after=driver.evaluate(m,y+eps*dy,.1)[1]['accounted']
                self.assertLess(abs((after-before)/(2*eps)+row['numerical_energy_defect_rate']),2e-4)
                self.assertLess(abs(row['power_residual']),1e-9)
                self.assertAlmostEqual(dy[-1],m.environment.damping*(y[11:14]@y[11:14]),places=12)

    def test_enabled_receiver_exact_continuation(self):
        h=checkpoint.hybrid;m=self.model();s=h.initial(m,speed=.001);e=h.accounted(m,s)
        for _ in range(10):s=h.step(m,s,1e-5,caps=(0.,1.))
        rows=[dict(time=0.,duty=0.,connected=True,isolated=False,dump=False,clutch_capacity=0.,brake_capacity=1.)]
        doc=checkpoint.pack(m,s,e,rows);model,state,_,_=checkpoint.unpack(checkpoint.base.contract.canonical(doc))
        self.assertEqual(model,m);self.assertEqual(h.step(model,state,1e-5,caps=(0.,1.)),h.step(m,s,1e-5,caps=(0.,1.)))
        self.assertGreater(state.physical[-1],0.)

    def test_unresolved_receiver_rejected(self):
        h=checkpoint.hybrid;m=replace(self.model(),environment=replace(self.model().environment,stiffness=1e15))
        with self.assertRaises(ValueError):h.step(m,h.initial(m),1e-5)


if __name__=='__main__':unittest.main()
