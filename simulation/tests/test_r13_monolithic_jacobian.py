import unittest
import numpy as np
from simulation.scripts.r13_monolithic_coulomb import evaluate_state,step,contact_values
from simulation.scripts import r13_penalty_jacobian_probe as geometry
from simulation.scripts.r13_monolithic_jacobian import jacobian,structure
from simulation.tests import test_r13_continuous_rotor_contact as continuous
from simulation.tests import test_r13_monolithic_coulomb as monolithic


class MonolithicJacobianTests(unittest.TestCase):
    def test_roundoff_boundary_derivative_predicts_outward_direction(self):
        from simulation.scripts.r13_monolithic_jacobian import impulse_derivatives
        model,x,v=monolithic.MonolithicCoulombTests().fixture(); n=x.size; dt=.01
        rho=np.ones(len(x)); pinned=np.ones(len(x),dtype=bool)
        _,_,pressure=contact_values(x[0],x[1],model.rest[0],model.stiffness,model.radius)
        bound=model.mu*pressure*dt; z=np.zeros(2*n+4); z[n+1]=np.nextafter(bound,0.)
        blocks,_,_,_=impulse_derivatives(z,x,dt,model.rest,model.radius,model.stiffness,model.mu,rho,pinned)
        # Radially outward at the disk boundary: projected impulse is constant,
        # so derivative of impulse-minus-projection is the identity in this direction.
        self.assertAlmostEqual(blocks[0,1,1],1.,places=12)

    def test_colored_core_and_global_row_match_individual_columns(self):
        for pinned_nodes in ((),(0,)):
            for impulse_scale in (1e-6,1e-3):
                model,y=continuous.ContinuousRotorTests().fixture(); x,v,w=model.unpack(y); count=len(x); n=x.size
                inverse=1/model.mass.copy(); inverse[list(pinned_nodes)]=0.
                pinned=np.zeros(count,dtype=bool); pinned[list(pinned_nodes)]=True
                rho=np.full(count,.01); dt=1e-7
                z=np.r_[v.ravel(),np.random.default_rng(8).normal(size=n)*impulse_scale,np.zeros(4)]
                z[2*n+1]=model.radius*w
                def fun(a):
                    return evaluate_state(a,x,v,model.rest,model.mass,inverse,model.inertia,model.ea,model.stiffness,
                                          model.radius,model.mu,model.external_forces,pinned,rho,dt,.1,w)[0]
                J=jacobian(fun,z,x,dt,model.rest,model.radius,model.stiffness,model.inertia,rho,pinned=pinned).toarray()
                analytic=jacobian(fun,z,x,dt,model.rest,model.radius,model.stiffness,model.inertia,rho,pinned=pinned,inverse=inverse,mu=model.mu).toarray()
                np.testing.assert_allclose(analytic,J,rtol=2e-5,atol=2e-7)
                dense=np.zeros_like(J)
                for column in range(len(z)):
                    h=1e-7*(1+abs(z[column])); plus=z.copy(); minus=z.copy(); plus[column]+=h; minus[column]-=h
                    dense[:,column]=(fun(plus)-fun(minus))/(2*h)
                np.testing.assert_allclose(J,dense,rtol=2e-5,atol=2e-7)
                np.testing.assert_allclose(J[2*n+1],dense[2*n+1],rtol=2e-5,atol=1e-9)

    def test_banded_root_agrees_with_dense_moving_case(self):
        model,y=continuous.ContinuousRotorTests().fixture(); x,v,w=model.unpack(y)
        dense=step(model,x,v,0.,w,1e-8,torque=.1)
        banded=step(model,x,v,0.,w,1e-8,torque=.1,solver='banded')
        np.testing.assert_allclose(banded.velocity,dense.velocity,atol=5e-9,rtol=0)
        np.testing.assert_allclose(banded.positions,dense.positions,atol=1e-12,rtol=0)
        self.assertAlmostEqual(banded.omega,dense.omega,places=8)
        self.assertLess(abs(banded.energy_defect_J),1e-9)

    def test_redundant_static_reactions_preserve_hold(self):
        model,x,v=monolithic.MonolithicCoulombTests().fixture()
        result=step(model,x,v,0.,0.,.01,torque=1.,solver='banded')
        self.assertLess(abs(result.omega),1e-8)
        self.assertLess(result.residual_m_s,1e-9)
        self.assertLess(abs(result.energy_defect_J),1e-9)
        np.testing.assert_array_equal(result.velocity[list(model.pinned)],0.)
        again=step(model,result.positions,result.velocity,result.angle,result.omega,.01,torque=1.,solver='banded')
        np.testing.assert_array_equal(again.positions,x)

    def test_cached_structure_is_read_only(self):
        for array in structure(5): self.assertFalse(array.flags.writeable)

    def test_value_only_contact_matches_full_geometry(self):
        rng=np.random.default_rng(7)
        segments=[(rng.normal(size=3),rng.normal(size=3)) for _ in range(30)]
        segments += [(np.array([.9,0.,0.]),np.array([.9,0.,1.])),
                     (np.array([2.,0.,0.]),np.array([3.,0.,0.])),
                     (np.array([3.,0.,0.]),np.array([2.,0.,0.]))]
        for a,b in segments:
            full=geometry.geometry(a,b,.03,1e6,1.); values=contact_values(a,b,.03,1e6,1.)
            np.testing.assert_array_equal(values[0],full[0]); np.testing.assert_array_equal(values[1],full[1])
            self.assertEqual(values[2],full[4])

    def test_zero_contact_disk_has_zero_velocity_derivative(self):
        from simulation.scripts.r13_monolithic_jacobian import impulse_derivatives
        model,x,v=monolithic.MonolithicCoulombTests().fixture(); n=x.size
        z=np.zeros(2*n+4); rho=np.ones(len(x)); pinned=np.ones(len(x),dtype=bool)
        matrices,weights,column,velocity_blocks=impulse_derivatives(z,x,.01,model.rest,model.radius,model.stiffness,0.,rho,pinned)
        np.testing.assert_array_equal(matrices,np.tile(np.eye(3),(len(x),1,1)))
        np.testing.assert_array_equal(column[:2*n],0.)
        np.testing.assert_array_equal(velocity_blocks,0.)

    def test_near_disk_boundary_uses_one_consistent_derivative_branch(self):
        model,x,v=monolithic.MonolithicCoulombTests().fixture(); count=len(x); n=x.size; dt=.001
        inverse=1/model.mass; pinned=np.zeros(count,dtype=bool); rho=np.full(count,.01)
        pressure=geometry.geometry(x[0],x[1],model.rest[0],model.stiffness,model.radius)[4]
        bound=model.mu*pressure*dt/rho[0]; z=np.zeros(2*n+4); z[n+1]=bound*(1-1e-9)
        def fun(a):
            return evaluate_state(a,x,v,model.rest,model.mass,inverse,model.inertia,model.ea,model.stiffness,
                                 model.radius,model.mu,model.external_forces,pinned,rho,dt,0.,0.)[0]
        full=jacobian(fun,z,x,dt,model.rest,model.radius,model.stiffness,model.inertia,rho,pinned=pinned,inverse=inverse,mu=model.mu).toarray()
        central=jacobian(fun,z,x,dt,model.rest,model.radius,model.stiffness,model.inertia,rho,pinned=pinned).toarray()
        direction=np.zeros_like(z); direction[1]=1.; direction[n+1]=-1.
        h=1e-8; one_sided=(fun(z+h*direction)-fun(z))/h
        self.assertAlmostEqual(float((full@direction)[n+1]),one_sided[n+1],delta=1e-6)
        # A broad central perturbation averages across stick/slip. Combining
        # that velocity block with a single-branch impulse block is inconsistent.
        mixed=full.copy(); mixed[n:2*n,:n]=central[n:2*n,:n]
        self.assertGreater(abs(float((mixed@direction)[n+1])-one_sided[n+1]),.1)

    def test_impulse_guess_changes_only_numerical_start(self):
        model,x,v=monolithic.MonolithicCoulombTests().fixture()
        first=step(model,x,v,0.,100.,.01,torque=1.,solver='banded')
        original=first.impulses.copy()
        cold=step(model,first.positions,first.velocity,first.angle,first.omega,.01,torque=1.,solver='banded')
        warm=step(model,first.positions,first.velocity,first.angle,first.omega,.01,torque=1.,solver='banded',impulse_guess=first.impulses)
        self.assertAlmostEqual(warm.omega,cold.omega,places=8)
        self.assertAlmostEqual(warm.friction_heat_J,cold.friction_heat_J,places=8)
        np.testing.assert_array_equal(first.impulses,original)
        for guess in (np.zeros((2,3)),np.full((1,3),np.nan)):
            with self.assertRaises(ValueError): step(model,x,v,0.,0.,.01,impulse_guess=guess)


if __name__=='__main__': unittest.main()
