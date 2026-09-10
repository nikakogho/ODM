from dataclasses import replace
import unittest
import numpy as np
from . import r17_cable_air as a
from . import r14_closed_material_drive as d
from simulation.src.odm_sim.r30_winding_inputs import reference


class AirTests(unittest.TestCase):
    def test_alternating_velocity_is_not_a_zero_drag_mode(self):
        p=np.array(((0.,0.,0.),(1.,0.,0.),(2.,0.,0.)))
        v=np.array(((0.,1.,0.),(0.,-1.,0.),(0.,1.,0.)))
        force,heat,work=a.forces(a.Air(),p,v,.005)
        self.assertGreater(heat,0.);self.assertLess(float(np.sum(force*v)),0.)
        self.assertAlmostEqual(float(np.sum(force*v))+heat-work,0.,places=14)

    def test_linear_reversal_quadrature_refines_to_analytic_heat(self):
        m=a.Air();expected=.5*m.density*.005*m.normal_coefficient/4
        errors=[]
        for n in (1,2,4,8):
            x=np.linspace(0.,1.,n+1);p=np.column_stack((x,0*x,0*x));v=np.column_stack((0*x,1-2*x,0*x))
            heat=a.forces(m,p,v,.005)[1];errors.append(abs(heat-expected))
        self.assertGreater(errors[0],1e-9)
        self.assertLess(max(errors[1:]),1e-16)

    def test_power_identity_and_wind_boost(self):
        rng=np.random.default_rng(73);p=rng.normal(size=(8,3));v=rng.normal(size=(8,3));m=a.Air(wind=(1.,2.,3.))
        force,heat,work=a.forces(m,p,v,.005)
        self.assertAlmostEqual(float(np.sum(force*v))+heat-work,0.,places=12);self.assertGreater(heat,0.)
        boost=np.array((3.,-.3,.6));ff,hh,ww=a.forces(replace(m,wind=tuple(map(float,np.asarray(m.wind)+boost))),p,v+boost,.005)
        np.testing.assert_allclose(ff,force,atol=1e-14);self.assertAlmostEqual(hh,heat,places=12)
        self.assertAlmostEqual(ww,work+float(force.sum(axis=0)@boost),places=12)

    def test_uniform_crossflow_analytical_force(self):
        p=np.array(((0.,0.,0.),(2.,0.,0.)));v=np.array(((0.,3.,0.),(0.,3.,0.)));m=a.Air()
        force,heat,work=a.forces(m,p,v,.005);expected=.5*m.density*m.normal_coefficient*.005*2*9
        self.assertAlmostEqual(force[:,1].sum(),-expected,places=14);self.assertAlmostEqual(heat,expected*3,places=14)

    def test_shared_material_power_and_external_momentum(self):
        for speed in (-.2,.2):
            m=d.Model(d.mechanical.Model(transport='energy_centered'),d.electrical.from_inputs(reference()),'compiled',air=a.Air(wind=(0.,1.,0.)))
            s=d.initial(m,length=1.,stretch=.9,speed=speed);y=np.asarray(s.mechanical);y[20:32]+=np.arange(12)*.02
            derivative,row=d.material(m,y);eps=1e-7
            lo=d.material(m,y-eps*derivative)[1];hi=d.material(m,y+eps*derivative)[1]
            residual=(hi['accounted']-lo['accounted'])/(2*eps)+row['air_heat_rate']-row['air_work_rate']
            self.assertLess(abs(residual),1e-8)
            np.testing.assert_allclose((hi['momentum']-lo['momentum'])/(2*eps),row['air_force'],atol=1e-8)

    def test_joined_heat_is_separate_and_restart_exact(self):
        m=d.Model(d.mechanical.Model(transport='energy_centered'),d.electrical.from_inputs(reference()),'compiled',air=a.Air(wind=(0.,1.,0.)))
        s=d.initial(m,length=1.,stretch=.9);before=d.accounted(m,s)
        for _ in range(50):s=d.step(m,s,1e-5)
        self.assertGreater(s.air_heat,0.);self.assertLess(abs(d.accounted(m,s)-before),1e-7)
        self.assertEqual(d.step(m,s,1e-5),d.step(m,replace(s),1e-5))

    def test_zero_air_and_invalid_inputs(self):
        p=np.array(((0.,0.,0.),(1.,0.,0.)));v=np.ones_like(p)
        force,heat,work=a.forces(a.Air(density=0.),p,v,.005);np.testing.assert_array_equal(force,0.);self.assertEqual(heat,0.)
        with self.assertRaises(ValueError):a.Air(density=-1.)
