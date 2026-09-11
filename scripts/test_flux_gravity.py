import unittest
from dataclasses import replace
import numpy as np
from scipy.integrate import solve_ivp
from scripts import ale_flux_reel as j


class FluxGravityTests(unittest.TestCase):
    def test_uniform_free_fall_recovers_zero_gravity_relative_motion(self):
        a=j.Model();b=replace(a,gravity=(0.,-9.81,0.));y=j.initial(a);duration=.002;results=[]
        for model in (a,b):
            result=solve_ivp(lambda t,y:j.evaluate(model,y)[0],(0,duration),y,method='DOP853',rtol=1e-10,atol=1e-12,max_step=1e-5);self.assertTrue(result.success);results.append(result.y[:,-1])
        expected=results[0].copy();gravity=np.asarray(b.gravity);expected[:3]+=.5*gravity*duration**2;expected[8:11]+=.5*gravity*duration**2;expected[3:6]+=gravity*duration;expected[11:14]+=gravity*duration;expected[14+3*a.cells:]+=np.tile(gravity*duration,a.cells)
        np.testing.assert_allclose(results[1],expected,atol=1e-11,rtol=0.)

    def test_weight_impulse_external_ports_and_potential_derivative(self):
        m=j.Model(gravity=(0.,-9.81,0.),winding=j.storage.Winding());y=j.initial(m,gradient=(0.,1.01,0.));forces=np.array([[1.,2.,3.],[-2.,1.,.5]]);dy,row=j.evaluate(m,y,3.,forces);eps=1e-6;a=j.evaluate(m,y-eps*dy,3.,forces)[1];b=j.evaluate(m,y+eps*dy,3.,forces)[1]
        np.testing.assert_allclose((b['momentum']-a['momentum'])/(2*eps),row['total_mass']*np.asarray(m.gravity)+sum(forces),atol=1e-8,rtol=0.)
        self.assertAlmostEqual((b['energy']-a['energy'])/(2*eps),row['external_power']-row['numerical_energy_defect_rate'],places=8)


if __name__=='__main__':unittest.main()
