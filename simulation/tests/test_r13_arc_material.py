import unittest
import numpy as np
from simulation.src.odm_sim import r13_arc_material as m


class ArcMaterialTests(unittest.TestCase):
    def test_uniform_map_exact_and_partition(self):
        for u in np.linspace(0,1,21):
            row=m.evaluate((1.,1.1),float(u),.102,100.)
            self.assertAlmostEqual(row['label'],1+.1*u,places=14)
            self.assertAlmostEqual(row['stretch'],1.02,places=14)
        nodes,weights=np.polynomial.legendre.leggauss(32)
        controls=(1.,1.015,1.04,1.065,1.1)
        integral=sum(w*m.evaluate(controls,float((u+1)/2),.102,100.)['measure']/2 for u,w in zip(nodes,weights))
        self.assertAlmostEqual(integral,controls[-1]-controls[0],places=14)

    def test_material_velocity_at_fixed_label_and_gradient(self):
        controls=np.array((1.,1.025,1.06,1.1)); u=.4; row=m.evaluate(tuple(map(float,controls)),u,.105,100.)
        for k in range(4):
            z=controls.astype(complex); z[k]+=1e-25j
            got=m.raw_evaluate(z,u,.105,100.)
            self.assertAlmostEqual(float(np.imag(got['stretch'])/1e-25),row['stretch_gradient'][k],places=11)
        rates=np.array((.1,-.2,.3,-.1)); udot=row['material_parameter_velocity_gradient']@rates
        self.assertAlmostEqual(float(row['label_gradient']@rates+row['measure']*udot),0.,places=14)

    def test_steady_nonuniform_tension_representation_refines(self):
        errors=[]
        for degree in (1,2,4,8):
            controls=m.fit_steady_tension(degree,.1,100.,10.,.3,3.14)
            error=max(abs(m.evaluate(controls,float(u),.1,100.)['tension']-10*np.exp(.3*3.14*u)) for u in np.linspace(0,1,101))
            errors.append(error)
        self.assertGreater(errors[0],1.)
        self.assertLess(errors[-1],1e-5)
        self.assertTrue(all(b<a*.2 for a,b in zip(errors,errors[1:])))

    def test_monotonicity_guards(self):
        for controls in ((0.,0.),(0.,.2,.1),(0.,float('nan'))):
            with self.assertRaises(m.EnergyError): m.evaluate(controls,.5,.1,100.)
        with self.assertRaises(m.EnergyError): m.evaluate((0.,.1),1.1,.1,100.)


if __name__=='__main__': unittest.main()
