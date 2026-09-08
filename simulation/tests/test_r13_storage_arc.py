import unittest
import numpy as np
from simulation.tests.test_r13_storage_chain import fixture
from simulation.src.odm_sim import r13_storage_chain as m


class StorageArcTests(unittest.TestCase):
    def test_linear_refinement_preserves_energy_and_material_field(self):
        model,s=fixture(); v=np.zeros(17); v[12:14]=.01; v[16]=.5; s=m.consistent_state(model,s.q,v)
        old=m.evaluate(model,s)
        for degree in (2,4,8):
            refined,t=m.refine_arc(model,s,degree); row=m.evaluate(refined,t)
            self.assertAlmostEqual(row['energy'],old['energy'],delta=1e-13)
            for a,b in zip(row['momenta'],old['momenta']): np.testing.assert_allclose(a,b,atol=1e-13,rtol=0)
            for u in np.linspace(0,1,8):
                b1=m.arc_point(model,np.array(s.q),u)[2]; b2=m.arc_point(refined,np.array(t.q),u)[2]
                np.testing.assert_allclose(b1@np.array(s.v),b2@np.array(t.v),atol=1e-13)

    def test_nonuniform_arc_preserves_join_kinematics_and_power(self):
        model,s=fixture(); model,s=m.refine_arc(model,s,2); q=np.array(s.q); q[17]-=.0001
        v=np.zeros(18); v[12]=.02; v[13]=-.01; v[17]=.03; v[16]=.5; s=m.consistent_state(model,q,v); q=np.array(s.q)
        tensions=[m.arc_parameters(model,q,u)[0]['tension'] for u in (0.,1.)]
        self.assertGreater(abs(tensions[1]-tensions[0]),.1)
        for func,u,arc_u in ((m.feed_point,1.,0.),(m.active_point,0.,1.)):
            p,_,b,t=func(model,q,u); pa,_,ba,ta,_=m.arc_point(model,q,arc_u)
            stretch=m.arc_parameters(model,q,arc_u)[0]['stretch']
            np.testing.assert_allclose(p,pa,atol=1e-14); np.testing.assert_allclose(b,ba,atol=1e-12)
            np.testing.assert_allclose(t,stretch*ta,atol=1e-13)
        row=m.evaluate(model,s); self.assertLess(abs(row['energy_rate']-row['constraint_power']),1e-11)
        self.assertLess(row['constraint_acceleration'],1e-9)

    def test_nonuniform_material_jacobian_and_constraint(self):
        model,s=fixture(); model,s=m.refine_arc(model,s,2); q=np.array(s.q); q[17]-=.0001
        # Fixed-u geometry derivative plus material-coordinate convection.
        u=.4; row,indices=m.arc_parameters(model,q,u); b=m.arc_point(model,q,u)[2]
        for k in indices:
            eps=1e-6; plus=q.copy(); minus=q.copy(); plus[k]+=eps; minus[k]-=eps
            # Solve the same material label on each perturbed mapping.
            values=[]
            for z in (minus,plus):
                uu=u
                for _ in range(8):
                    rr,_=m.arc_parameters(model,z,uu); uu-=(rr['label']-row['label'])/rr['measure']
                values.append(m.arc_point(model,z,uu)[0])
            np.testing.assert_allclose((values[1]-values[0])/(2*eps),b[:,k],atol=1e-8,rtol=1e-7)

    def test_partial_slack_arc_energy_gradient(self):
        controls=np.array((0.,.04,.1)); nodes,weights=np.polynomial.legendre.leggauss(16); nodes=(nodes+1)/2; weights=weights/2
        def energy(z): return m.arc_material.elastic_integral(z,.1,100.,nodes,weights)
        for k in range(3):
            plus=controls.copy(); minus=controls.copy(); plus[k]+=1e-7; minus[k]-=1e-7
            z=controls.astype(complex); z[k]+=1e-25j
            self.assertAlmostEqual(float((energy(plus)-energy(minus))/2e-7),float(np.imag(energy(z))/1e-25),delta=1e-7)


if __name__=='__main__': unittest.main()
