import unittest
from dataclasses import replace
import numpy as np
from scripts import implicit_drive_trial as candidate
from experiments import variational_environment as e,variational_winding as w
from simulation.src.odm_sim.r30_winding_inputs import reference


class ImplicitDriveTests(unittest.TestCase):
    def model(self):return candidate.d.Model(w.Model(cells=2,ea=6000.),candidate.d.electrical.from_inputs(reference()),'compiled')

    def test_all_modes_agree_with_small_explicit_steps_and_energy(self):
        m=self.model();env=e.Environment(m.mechanical,dissipation=e.dissipation.Parameters(air_density=0.,strain_viscosity=6.))
        for mode in ('free','clutch','brake','both'):
            initial=candidate.d.initial(m,mode=mode,length=.3,stretch=1.001);s=initial;energy=candidate.d.accounted(m,s);result,stats=candidate.step(m,s,1e-5,request=-1.,environment=env,tolerance=1e-10)
            for _ in range(100):s=candidate.d.step(m,s,1e-7,request=-1.,environment=env)
            for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(result,key),getattr(s,key),atol=1e-7,rtol=0.)
            self.assertLess(abs(candidate.d.accounted(m,result)-energy),1e-7);self.assertGreater(stats['evaluations'],0)

    def test_capacity_and_input_failures_not_silently_accepted(self):
        m=self.model();s=candidate.d.initial(m,mode='both',length=.3,stretch=1.01)
        with self.assertRaises(candidate.d.CapacityTransition):candidate.step(m,s,1e-5,brake_capacity=1e-12)
        with self.assertRaises(ValueError):candidate.step(m,s,1.,brake_capacity=10.)
        with self.assertRaises(RuntimeError):candidate.step(m,candidate.d.initial(m),1e-5,maximum_evaluations=1)

    def test_isolation_and_doubling_with_initial_current(self):
        m=self.model();s=candidate.d.initial(m,length=.3);s=replace(s,circuit=(1.,*s.circuit[1:]));whole,_=candidate.step(m,s,1e-4,isolated=True);half,_=candidate.step(m,s,5e-5,isolated=True);half,_=candidate.step(m,half,5e-5,isolated=True)
        self.assertTrue(whole.isolated);self.assertGreater(whole.circuit[7],0.)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(whole,key),getattr(half,key),atol=1e-7,rtol=0.)


if __name__=='__main__':unittest.main()
