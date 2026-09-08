import unittest
import math
import numpy as np
from simulation.src.odm_sim import r13_storage_chain as m


def fixture(gravity=(0.,0.,0.),stretch=1.02):
    storage=m.winding.Helix(density=.2)
    stored=4*math.pi*storage.arc_per_radian; feed=.3/stretch; arc=.05*math.pi/2/stretch
    cable=m.spatial.Model(length=stored+feed+arc+1.,density=.2,gravity=gravity,quadrature_order=8)
    p,_=m.winding.point(storage,stored)
    model=m.Model(cable,storage,storage_offset=(.05-storage.radius,-.3,float(-p[2])))
    q=np.zeros(17); q[6:9]=(-stretch,.05,0.); q[12]=stored+feed; q[13]=q[12]+arc; q[15]=stored; q[16]=-4*math.pi
    return model,m.consistent_state(model,q)


class StorageChainTests(unittest.TestCase):
    def test_continuous_material_velocity_at_both_feed_boundaries(self):
        model,s=fixture(); q=np.array(s.q); rng=np.random.default_rng(1316)
        s=m.consistent_state(model,q,rng.normal(size=17)*.1); q=np.array(s.q); v=np.array(s.v)
        point,_,b,t=m.feed_point(model,q,0.)
        p,geom,tangent,_=m.storage_point(model,q)
        np.testing.assert_allclose(point,p,atol=1e-14); np.testing.assert_allclose(t,tangent,atol=1e-14)
        # Wound material velocity has no cut-rate term: the label is fixed.
        wound=geom.copy(); wound[:,15]=0.
        np.testing.assert_allclose(b@v,wound@v,atol=1e-13)
        p1,_,b1,t1=m.feed_point(model,q,1.); pa,_,ba,ta,_=m.arc_point(model,q,0.)
        np.testing.assert_allclose(p1,pa,atol=1e-14); np.testing.assert_allclose(b1,ba,atol=1e-13)
        np.testing.assert_allclose(t1,model.cable.radius*model.cable.wrap_angle/(q[13]-q[12])*ta,atol=1e-14)

    def test_fixed_material_label_jacobian(self):
        model,s=fixture(); q=np.array(s.q); u=.37; label=q[15]+u*(q[12]-q[15]); b=m.feed_point(model,q,u)[2]
        for k in range(17):
            plus=q.copy(); minus=q.copy(); plus[k]+=1e-6; minus[k]-=1e-6
            up=(label-plus[15])/(plus[12]-plus[15]); um=(label-minus[15])/(minus[12]-minus[15])
            numeric=(m.feed_point(model,plus,up)[0]-m.feed_point(model,minus,um)[0])/2e-6
            np.testing.assert_allclose(numeric,b[:,k],atol=2e-9,rtol=1e-7)

    def test_closed_power_constraint_and_noether_identities(self):
        model,start=fixture(); rng=np.random.default_rng(1317)
        for _ in range(8):
            s=m.consistent_state(model,start.q,rng.normal(size=17)*.03); row=m.evaluate(model,s)
            self.assertGreater(np.linalg.eigvalsh(row['mass'])[0],0.)
            self.assertLess(abs(row['energy_rate']-row['constraint_power']),1e-12)
            self.assertLess(row['constraint_acceleration'],1e-10); self.assertLess(row['constraint_speed'],1e-14)
            q=np.array(s.q); v=np.array(s.v); a=row['acceleration']; eps=1e-6; values=[]
            for sign in (-1,1):
                z=q+sign*eps*v; speed=v+sign*eps*a; matrix,_=m.integrals(model,z); p=matrix@speed; _,j=m.spatial.rotation(z[9:12])
                values.append((p[:3]+p[3:6]+p[6:9],np.cross(z[:3],p[:3])+np.cross(z[3:6],p[3:6])+np.cross(z[6:9],p[6:9])+np.linalg.solve(j.T,p[9:12])))
            for before,after in zip(*values): self.assertLess(float(np.linalg.norm((after-before)/(2*eps))),2e-8)

    def test_freefall_has_no_spurious_material_or_rotor_acceleration(self):
        model,s=fixture((0.,0.,-9.81),.98); row=m.evaluate(model,s)
        expected=np.zeros(17); expected[[2,5,8]]=-9.81
        np.testing.assert_allclose(row['acceleration'],expected,atol=1e-10)

    def test_coupled_evolution_preserves_energy_inventory_and_constraint(self):
        model,start=fixture(); v=np.zeros(17); v[15]=-.03; v[16]=1.; start=m.consistent_state(model,start.q,v)
        initial=m.evaluate(model,start); s=start
        for _ in range(10): s=m.step(model,s,1e-5)
        row=m.evaluate(model,s)
        self.assertLess(abs(row['energy']-s.work-s.constraint_work-initial['energy']),1e-8)
        self.assertLess(row['constraint_gap'],1e-10); self.assertLess(row['constraint_speed'],1e-9)
        for a,b in zip(initial['momenta'],row['momenta']): np.testing.assert_allclose(a,b,atol=1e-10,rtol=0)
        self.assertEqual(row['material_mass'],initial['material_mass']); self.assertNotEqual(s.q[15],start.q[15])


if __name__=='__main__': unittest.main()
