import unittest
import math
import numpy as np
from simulation.src.odm_sim import r13_spatial_ale as m


def fixture(stretch=1.01, gravity=(0.,0.,0.)):
    arc=.05*math.pi/2/stretch
    model=m.Model(length=2+arc,gravity=gravity)
    q=(.05,-stretch,0., 0.,0.,0., -stretch,.05,0., 0.,0.,0., 1.,1+arc,0.)
    return model,m.State(q,(0.,)*15)


class SpatialALETests(unittest.TestCase):
    def test_moving_material_velocity_and_tangent_are_continuous(self):
        model,state=fixture(); q=np.array(state.q); q[:3]+=(.1,.02,-.05); q[9:12]=(.1,.2,-.1)
        for side,u,arc_u in (('feed',1.,0.),('active',0.,1.)):
            point,_,b,derivative=m.outer_point(model,q,u,side)
            arc,_,ba,t,_=m.arc_point(model,q,arc_u)
            np.testing.assert_allclose(point,arc,atol=1e-14)
            np.testing.assert_allclose(b,ba,atol=1e-14)
            np.testing.assert_allclose(derivative,model.radius*model.wrap_angle/(q[13]-q[12])*t,atol=1e-14)
        # Differentiate at a fixed material label, not at fixed element u.
        for side,u in (('feed',.41),('active',.63)):
            _,_,b,_=m.outer_point(model,q,u,side)
            label=u*q[12] if side=='feed' else q[13]+u*(model.length-q[13])
            for k in range(15):
                plus=q.copy(); minus=q.copy(); plus[k]+=1e-6; minus[k]-=1e-6
                up=label/plus[12] if side=='feed' else (label-plus[13])/(model.length-plus[13])
                um=label/minus[12] if side=='feed' else (label-minus[13])/(model.length-minus[13])
                numeric=(m.outer_point(model,plus,up,side)[0]-m.outer_point(model,minus,um,side)[0])/2e-6
                np.testing.assert_allclose(numeric,b[:,k],atol=2e-10,rtol=1e-7)

    def test_rotation_jacobian_matches_geometric_derivative(self):
        model,state=fixture(); q=np.array(state.q); q[9:12]=(.2,-.3,.1)
        point,jac,*_=m.arc_point(model,q,.37)
        for k in range(12):
            plus=q.copy(); minus=q.copy(); plus[k]+=1e-6; minus[k]-=1e-6
            numeric=(m.arc_point(model,plus,.37)[0]-m.arc_point(model,minus,.37)[0])/2e-6
            np.testing.assert_allclose(numeric,jac[:,k],atol=1e-10,rtol=1e-8)
        r,j=m.rotation(q[9:12]); np.testing.assert_allclose(r.T@r,np.eye(3),atol=1e-15)

    def test_mass_and_potential_derivatives_independent_finite_difference(self):
        model,state=fixture(); q=np.array(state.q); q[9:12]=(.01,-.02,.005)
        dm,dv=m.derivatives(model,q)
        self.assertGreater(np.linalg.eigvalsh(m.mass(model,q))[0],0.)
        for k in range(15):
            plus=q.copy(); minus=q.copy(); plus[k]+=1e-6; minus[k]-=1e-6
            np.testing.assert_allclose((m.mass(model,plus)-m.mass(model,minus))/2e-6,dm[:,:,k],atol=2e-8,rtol=2e-7)
            self.assertAlmostEqual(float((m.potential(model,plus)-m.potential(model,minus))/2e-6),dv[k],delta=1e-6)

    def test_noether_and_power_identity(self):
        model,state=fixture(); rng=np.random.default_rng(1314)
        for _ in range(12):
            v=rng.normal(size=15)*.01; q=np.array(state.q); q[9:12]=rng.normal(size=3)*.01
            state2=m.State(tuple(map(float,q)),tuple(map(float,v)))
            row=m.evaluate(model,state2); a=row['acceleration']
            self.assertLess(abs(row['energy_rate']),1e-12)
            eps=1e-6
            before=m.momenta(model,q-eps*v,v-eps*a); after=m.momenta(model,q+eps*v,v+eps*a)
            for p0,p1 in zip(before,after): self.assertLess(np.max(abs((p1-p0)/(2*eps))),1e-8)
            force=rng.normal(size=15)
            forced=m.evaluate(model,state2,force,check_contact=False)
            self.assertLess(abs(forced['energy_rate']-forced['power']),1e-12)

    def test_uniform_freefall(self):
        model,state=fixture(.99,(0.,0.,-9.81)); row=m.evaluate(model,state)
        expected=np.zeros(15); expected[2]=expected[5]=expected[8]=-9.81
        np.testing.assert_allclose(row['acceleration'],expected,atol=1e-12)
        self.assertAlmostEqual(row['minimum_normal_per_length'],0.,delta=1e-10)

    def test_prescribed_steady_arc_recovers_centrifugal_pressure(self):
        model,state=fixture(); speed=.2; stretch=1.01; v=np.zeros(15)
        v[1]=speed; v[6]=-speed; v[12:14]=-speed/stretch
        state=m.State(state.q,tuple(map(float,v)))
        free=m.evaluate(model,state)
        # Independent constraint reaction needed to maintain zero mesh acceleration.
        row=m.evaluate(model,state,-free['mass']@free['acceleration'])
        np.testing.assert_allclose(row['acceleration'],0.,atol=1e-12)
        expected=(model.ea*(stretch-1)-model.density*speed**2/stretch)/model.radius
        self.assertAlmostEqual(row['minimum_normal_per_length'],expected,delta=1e-10)

    def test_closed_evolution_refines_energy_and_momenta(self):
        model,start=fixture(); v=np.zeros(15); v[12:14]=.01; v[9:12]=(.02,-.01,.03)
        start=m.State(start.q,tuple(map(float,v))); initial=m.evaluate(model,start); errors=[]
        for dt in (1e-4,5e-5,2.5e-5):
            state=start
            for _ in range(round(.001/dt)): state=m.step(model,state,dt)
            row=m.evaluate(model,state); errors.append(abs(row['energy']-initial['energy']))
            for p0,p1 in zip(initial['momenta'],row['momenta']): np.testing.assert_allclose(p0,p1,atol=1e-9,rtol=0)
            self.assertEqual(row['material_mass'],initial['material_mass'])
        self.assertLess(max(errors),1e-7)
        self.assertLess(errors[-1],max(1e-12,errors[0]*.1))

    def test_contact_loss_and_domain_guards(self):
        model,state=fixture(.99); velocity=np.zeros(15); velocity[12:14]=2.
        state=m.State(state.q,tuple(map(float,velocity)))
        self.assertLess(m.evaluate(model,state,check_contact=False)['minimum_normal_per_length'],0.)
        with self.assertRaisesRegex(m.EnergyError,'unilateral'): m.evaluate(model,state)
        with self.assertRaisesRegex(m.EnergyError,'timestep'): m.step(model,state,.1)
        with self.assertRaisesRegex(m.EnergyError,'negative'): m.evaluate(model,m.State(state.q,state.v,-1.))


if __name__=='__main__': unittest.main()
