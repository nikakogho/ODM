import unittest
from dataclasses import replace
import numpy as np
from scripts import compliant_receiver_person as c,carrier_person_join as person
from scripts.test_carrier_person_join import model


class ReceiverTests(unittest.TestCase):
    def test_full_stiffness_preload_recovers_supported_reference(self):
        from scripts import supported_carrier_person as fixture
        ideal,y,duty,_=fixture.initial(8);expected,row=person.evaluate(ideal,y,duty,(150.,0.))
        free=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
        for stiffness in (1e4,1e5,1e6):
            anchor=tuple(map(float,y[18:21]+row['anchor_reaction']/stiffness))
            m=c.Model(free,anchor,stiffness=(stiffness,)*3);actual,result=c.evaluate(m,np.r_[y,0.],duty,(150.,0.))
            np.testing.assert_allclose(actual[:-1],expected,atol=2e-8,rtol=1e-10)
            self.assertEqual(actual[-1],0.);self.assertEqual(result['total_mass'],row['total_mass'])
            np.testing.assert_allclose(result['receiver_force'],row['anchor_reaction'],atol=1e-9)
            self.assertGreater(result['receiver_potential'],0.)

    def test_force_potential_gradient_and_passive_power(self):
        base=model();m=c.Model(base,(1.1,.1,.2));y=np.r_[person.initial(base),0.]
        y[21:24]=(.1,-.2,.3);original=y.copy();force,u,heat,rate=c.receiver(m,y)
        self.assertGreater(heat,0.);self.assertAlmostEqual(float(force@y[21:24]+rate+heat),0.,places=10)
        conservative=force+np.array(m.damping)*y[21:24]
        for i in range(3):
            d=np.zeros(m.size);d[18+i]=1e-6
            gradient=(c.receiver(m,y+d)[1]-c.receiver(m,y-d)[1])/2e-6
            self.assertAlmostEqual(gradient,-conservative[i],delta=1e-5)
        np.testing.assert_array_equal(y,original)

    def test_exact_local_force_and_heat_ownership(self):
        base=model();y0=person.initial(base);m=c.Model(base,tuple(map(float,y0[18:21])),damping=(3.,4.,5.));y=np.r_[y0,0.]
        y[21:24]=(.01,.02,-.03);a,row=c.evaluate(m,y);b,old=person.evaluate(base,y[:-1]);force,u,heat,_=c.receiver(m,y)
        expected=np.r_[b,heat];expected[21:24]+=force/base.drive.mechanical.carrier.hook_mass
        np.testing.assert_array_equal(a,expected);self.assertEqual(row['accounted'],old['accounted']+u)
        self.assertEqual(row['total_mass'],old['total_mass']);self.assertLess(abs(row['receiver_power_balance']),1e-12)

    def test_invalid_or_duplicate_anchor_rejected(self):
        base=model()
        for kwargs in ({'stiffness':(0.,1.,1.)},{'damping':(-1.,0.,0.)},{'anchor':(True,0.,0.)}):
            with self.assertRaises(ValueError):c.Model(base,**{'anchor':(0.,0.,0.),**kwargs})
        fixed=replace(base,drive=replace(base.drive,mechanical=replace(base.drive.mechanical,fixed_hook=(1.,0.,0.))))
        with self.assertRaises(ValueError):c.Model(fixed,(1.,0.,0.))


if __name__=='__main__':unittest.main()
