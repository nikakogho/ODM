from dataclasses import replace
import unittest
import numpy as np
from . import r14_closed_material_drive as j
from simulation.src.odm_sim.r30_winding_inputs import reference


class ClosedMaterialBrakeTests(unittest.TestCase):
    def model(self,backend='compiled'):
        return j.Model(j.mechanical.Model(),j.electrical.from_inputs(reference()),backend)

    def test_grounding_conserves_linear_momentum_and_accounts_stop_heat(self):
        m=self.model();s=j.initial(m,stretch=1.01,speed=.1)
        y=np.asarray(s.mechanical);r=j.material(m,y)[1]['radius'];s=replace(s,gear_omega=float(y[7]/r))
        before=j.accounted(m,s);p=j.material(m,y)[1]['momentum']
        y,w,q,impulse=j.ground(m,y,s.gear_omega,10.,10.,.1)
        end=replace(s,mechanical=tuple(map(float,y)),gear_omega=w,brake_heat=q,brake_housing_impulse=impulse)
        self.assertEqual(y[7],0.);self.assertEqual(w,0.);self.assertGreater(q,0.)
        self.assertAlmostEqual(j.accounted(m,end),before,places=8)
        np.testing.assert_allclose(j.material(m,y)[1]['momentum'],p,atol=1e-12,rtol=0.)

    def test_disconnected_drive_is_not_braked(self):
        m=self.model();s=j.initial(m,speed=.1);y=np.asarray(s.mechanical)
        _,w,_,_=j.ground(m,y,-4.,0.,10.,.1);self.assertEqual(w,-4.)

    def test_loaded_hold_connected_and_disconnected_has_no_creep_or_heat(self):
        for capacity in (0.,10.):
            m=self.model();s=j.initial(m,stretch=1.01);before=s
            for _ in range(1000):s=j.step(m,s,.0001,capacity=capacity,brake=1.,isolated=True,hook_force=(1.,0.,0.),body_force=(-1.,0.,0.))
            self.assertEqual(s.mechanical[6],before.mechanical[6]);self.assertEqual(s.mechanical[7],0.)
            self.assertEqual(s.brake_heat,0.);self.assertEqual(s.clutch_heat,0.)
            self.assertGreater(s.brake_housing_impulse,0.)

    def test_weak_brake_cannot_hold(self):
        m=self.model();s=j.initial(m,stretch=1.01);before=s
        for _ in range(100):s=j.step(m,s,.0001,brake=.001,isolated=True,hook_force=(1.,0.,0.),body_force=(-1.,0.,0.))
        self.assertGreater(s.mechanical[6],before.mechanical[6]+1e-6);self.assertGreater(s.brake_heat,0.)

    def test_moving_stop_does_not_resume_creep_when_loaded(self):
        m=self.model();s=j.initial(m,stretch=1.01,speed=.1);r=j.material(m,np.asarray(s.mechanical))[1]['radius']
        s=replace(s,gear_omega=float(s.mechanical[7]/r));before=j.accounted(m,s)
        for _ in range(500):s=j.step(m,s,.0001,capacity=10.,brake=1.,isolated=True,hook_force=(1.,0.,0.),body_force=(-1.,0.,0.))
        stopped=s
        for _ in range(500):s=j.step(m,s,.0001,capacity=10.,brake=1.,isolated=True,hook_force=(1.,0.,0.),body_force=(-1.,0.,0.))
        self.assertEqual(s.mechanical[6],stopped.mechanical[6]);self.assertEqual(s.mechanical[7],0.)
        self.assertLess(abs(j.accounted(m,s)-before),1e-5)

    def test_reference_and_compiled_brake_trajectory(self):
        m=self.model();r=self.model('reference');a=j.initial(m,stretch=1.01,speed=.1);b=a
        for _ in range(100):
            a=j.step(m,a,1e-5,capacity=10.,brake=1.,request=-10.)
            b=j.step(r,b,1e-5,capacity=10.,brake=1.,request=-10.)
        np.testing.assert_allclose(a.mechanical,b.mechanical,atol=1e-11,rtol=1e-10)
        np.testing.assert_allclose(a.electrical,b.electrical,atol=1e-10,rtol=1e-10)

    def test_invalid_state_and_brake_inputs(self):
        m=self.model();s=j.initial(m)
        for kwargs in (dict(brake=-1.),dict(brake=True),dict(request=float('nan')),dict(hook_force=(1.,2.))):
            with self.assertRaises(ValueError):j.step(m,s,.0001,**kwargs)
        with self.assertRaises(ValueError):j.step(m,replace(s,mechanical=(0.,)),.0001)
        with self.assertRaises(ValueError):replace(m,numerical_backend='unknown')
