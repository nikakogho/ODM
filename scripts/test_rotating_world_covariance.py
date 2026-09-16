"""Coordinate-frame invariance: rotating the world must not change physics."""
from dataclasses import replace
import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import carrier_current_join as current
from scripts.test_carrier_current_join import fixture


def rotate_state(y, rotation, cells):
    out=y.copy(); body=current.cable.carrier
    r,j=body.reference.rotation(y[3:6])
    out[3:6]=Rotation.from_matrix(rotation@r).as_rotvec()
    _,new_j=body.reference.rotation(out[3:6])
    out[12:15]=np.linalg.solve(new_j,rotation@j@y[12:15])
    for start in (0,9,18,21):out[start:start+3]=rotation@y[start:start+3]
    out[24:24+6*cells]=(y[24:24+6*cells].reshape(-1,3)@rotation.T).ravel()
    return out


def angular_acceleration(y,dy):
    q=y[3:6];v=y[12:15]
    _,j=current.cable.carrier.reference.rotation(q)
    _,complex_j=current.cable.carrier.reference.rotation(q+1e-25j*v)
    return j@dy[12:15]+complex_j.imag@v/1e-25


class WorldCovarianceTests(unittest.TestCase):
    def test_world_rotation_preserves_current_loads_energy_and_acceleration(self):
        rng=np.random.default_rng(130904)
        for flux in ('scalar','directional'):
            for anchored in (False,True):
                for stretch in (.99,1.02):
                    for sign in (-1,1):
                        m=fixture();body=replace(m.mechanical.carrier,gravity=(.3,-9.81,.4),outlet=(.1,.2,-.05),drum_center=(.02,-.03,.01))
                        m=replace(m,mechanical=replace(m.mechanical,carrier=body,flux=flux))
                        y=current.initial(m,gradient=(stretch,0.,0.),speed=sign*.02)
                        y[:6]=rng.normal(size=6)*.15;y[9:15]=rng.normal(size=6)*.02
                        y[16:18]=rng.normal(size=2)*.1
                        if anchored:
                            y[21:24]=0.;m=replace(m,mechanical=replace(m.mechanical,fixed_hook=tuple(y[18:21])))
                        r=Rotation.from_rotvec(rng.normal(size=3)*.3).as_matrix()
                        transformed=rotate_state(y,r,m.mechanical.cells)
                        new_body=replace(body,gravity=tuple(map(float,r@np.array(body.gravity))))
                        new_mech=replace(m.mechanical,carrier=new_body,fixed_hook=tuple(transformed[18:21]) if anchored else None)
                        new_model=replace(m,mechanical=new_mech)
                        a,ra=current.evaluate(m,y,.1,(.02,.03))
                        b,rb=current.evaluate(new_model,transformed,.1,(.02,.03))
                        for start in (9,21):np.testing.assert_allclose(b[start:start+3],r@a[start:start+3],atol=2e-9,rtol=2e-9)
                        np.testing.assert_allclose(angular_acceleration(transformed,b),r@angular_acceleration(y,a),atol=2e-9,rtol=2e-9)
                        np.testing.assert_allclose(b[15:18],a[15:18],atol=2e-9,rtol=2e-9)
                        n=m.mechanical.cells
                        np.testing.assert_allclose(b[24:24+6*n].reshape(-1,3),a[24:24+6*n].reshape(-1,3)@r.T,atol=2e-9,rtol=2e-9)
                        np.testing.assert_allclose(b[24+6*n:],a[24+6*n:],atol=2e-9,rtol=2e-9)
                        for field in ('energy','accounted','numerical_energy_defect_rate'):
                            self.assertAlmostEqual(ra[field],rb[field],delta=1e-8)
                        for field in ('momentum','angular_momentum','anchor_reaction'):
                            np.testing.assert_allclose(rb[field],r@ra[field],atol=2e-9,rtol=2e-9)
                        self.assertEqual(ra['modes'],rb['modes'])


if __name__=='__main__':unittest.main()
