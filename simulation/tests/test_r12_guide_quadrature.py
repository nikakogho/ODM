from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r11_spatial_cable as m


def fixture(n,order=8):
    guide=m.Guide(quadrature_order=order,damping=0,friction=0)
    model=m.Model(cells=n,bending_stiffness=0,guides=(guide,),gravity=(0.,0.,0.))
    p=tuple((float(x),.05,0.) for x in np.linspace(-.1,.1,n+1))
    return model,m.State(0.,.19,p,((0.,0.,0.),)*(n+1),impulse=(0.,0.,0.))


class GuideQuadratureTests(unittest.TestCase):
    def test_patch_integral_independent_of_straight_mesh(self):
        values=[]
        for n in (2,4,8,16,32):
            model,s=fixture(n)
            values.append(float(np.sum(model.additional_terms(s)['force'],axis=0)[1]))
        self.assertLess(max(values)-min(values),1e-10)

    def test_partial_patch_force_is_energy_gradient(self):
        model,s=fixture(2,16); row=model.additional_terms(s); eps=1e-7
        p=np.array(s.positions)
        for i in range(3):
            for axis in range(3):
                plus=p.copy(); minus=p.copy(); plus[i,axis]+=eps; minus[i,axis]-=eps
                a=model.additional_terms(replace(s,positions=tuple(map(tuple,plus))))['energy']
                b=model.additional_terms(replace(s,positions=tuple(map(tuple,minus))))['energy']
                self.assertAlmostEqual(-(a-b)/(2*eps),row['force'][i,axis],places=8)

    def test_no_contact_and_parallel_contact(self):
        g=m.Guide(quadrature_order=8)
        self.assertEqual(m.contact_samples(g,np.array((0.,.1,0.)),np.array((1.,0.,0.)),.0525),())
        samples=m.contact_samples(g,np.array((0.,.05,0.)),np.zeros(3),.0525)
        self.assertAlmostEqual(sum(w for _,w in samples),1.)

    def test_bad_orders(self):
        for value in (True,-1,3,32):
            with self.assertRaises(m.EnergyError): m.Guide(quadrature_order=value)


if __name__=='__main__': unittest.main()
