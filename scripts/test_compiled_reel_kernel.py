import unittest
from dataclasses import replace
import numpy as np
from scripts import compiled_reel_kernel as c


class CompiledReelTests(unittest.TestCase):
    def compare(self,m,y,force=2.,parts=None):
        args=dict(drive_force=force,forces=((1.,2.,3.),(-2.,1.,0.)),gradient_parts=parts)
        a,ar=c.reference.evaluate(m,y,**args);b,br=c.evaluate(m,y,**args)
        np.testing.assert_allclose(a,b,rtol=1e-11,atol=1e-7)
        for key in ar:
            if key in ('scope','storage_model'):continue
            np.testing.assert_allclose(ar[key],br[key],rtol=1e-10,atol=1e-7,err_msg=key)

    def test_seeded_stiff_soft_slack_taut_and_geometry(self):
        rng=np.random.default_rng(192)
        for i in range(100):
            m=c.reference.Model(cells=(4,8)[i%2],gravity=(0.,-9.81,0.),material=c.reference.f.Material((100.,2.5e6)[i%2],.015),winding=c.reference.storage.Winding() if i%3 else None)
            y=c.reference.initial(m,speed=float(rng.uniform(-.3,.3)),gradient=(float(rng.uniform(.8,1.1)),.03,.02));y[14:]+=rng.normal(size=len(y)-14)*.002
            self.compare(m,y)

    def test_stiff_increment_law(self):
        m=c.reference.Model(cells=4,material=c.reference.f.Material(2.5e6,.015));y=c.reference.initial(m)
        base=y[14:26].reshape(4,3).copy();inc=np.random.default_rng(3).normal(size=(4,3))*1e-12;y[14:26]=(base+inc).ravel();self.compare(m,y,parts=(base,inc))

    def test_invalid_input(self):
        m=c.reference.Model();y=c.reference.initial(m)
        for bad in (y[:-1],y*np.nan):
            with self.assertRaises(ValueError):c.evaluate(m,bad)


if __name__=='__main__':unittest.main()
