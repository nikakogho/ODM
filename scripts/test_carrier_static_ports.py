import unittest
import numpy as np
from scripts import carrier_static_ports as s,carrier_current_join as current
from scripts.test_carrier_current_join import fixture
from experiments import variational_ports as reference


class StaticPortTests(unittest.TestCase):
    def test_matches_existing_exact_coordinate_map(self):
        m=fixture().mechanical.carrier
        for clutch,brake in ((True,False),(False,True),(True,True)):
            q=np.zeros(9);q[6]=1.;v=np.zeros(9);v[6]=0. if brake else .2;v[8]=v[6]/s.c.geometry(m,1.)[0] if clutch else .4
            a=s.Sticking(m,q,v,clutch=clutch,brake=brake)
            qq=np.zeros(m.size);vv=np.zeros(m.size);idx=[0,1,2,3,4,5,6,m.size-2,m.size-1];qq[idx]=q;vv[idx]=v
            b=reference.Sticking(m,qq,vv,clutch=clutch,brake=brake)
            for length in (.3,1.,2.):
                z=a.q.copy();zz=b.q.copy()
                if not brake:z[np.flatnonzero(a.active==6)[0]]=length;zz[np.flatnonzero(b.active==6)[0]]=length
                np.testing.assert_allclose(a.expand(z),b.expand(zz)[idx],atol=1e-14)
                eps=1e-25
                jac=np.column_stack([a.expand(z.astype(complex)+1j*eps*np.eye(len(z))[i]).imag/eps for i in range(len(z))])
                np.testing.assert_allclose(jac,a.mapping(z),atol=1e-12)

    def test_projection_matches_instantaneous_coulomb(self):
        m=fixture();rng=np.random.default_rng(401)
        for clutch,brake in ((True,False),(False,True),(True,True)):
            y=current.initial(m,speed=0. if brake else .1);q=y[:9];v=y[9:18];q[3:6]=rng.normal(size=3)*.1;v[:6]=rng.normal(size=6)*.1
            v[8]=v[6]/s.c.geometry(m.mechanical.carrier,q[6])[0] if clutch else .4
            lock=s.Sticking(m.mechanical.carrier,q,v,clutch=clutch,brake=brake)
            dy,free=current.evaluate(m,y,.1);actual,row=current.evaluate(m,y,.1,(1000. if clutch else 0.,1000. if brake else 0.))
            _,full,loads=lock.response(lock.q,lock.v,dy[9:18],s.c.mass(m.mechanical.carrier,q))
            np.testing.assert_allclose(full,actual[9:18],atol=1e-8)
            for k,val in loads.items():self.assertAlmostEqual(val,row['port_forces'][0 if k=='clutch' else 1],delta=1e-8)
            self.assertLess(abs(v@s.c.mass(m.mechanical.carrier,q)@(full-dy[9:18])),1e-9)

    def test_slipping_state_cannot_be_silently_locked(self):
        m=fixture().mechanical.carrier;q=np.zeros(9);q[6]=1.;v=np.zeros(9);v[6]=.1
        for kwargs in (dict(brake=True),dict(clutch=True),dict(clutch=1)):
            with self.assertRaises(ValueError):s.Sticking(m,q,v,**kwargs)


if __name__=='__main__':unittest.main()
