from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r13_inventory_contact as m
from simulation.src.odm_sim import r13_articulated_hybrid as runtime
from simulation.tests.test_r13_material_thermal import compiled_fixture


def fixture(speed=-.1):
    model,state=compiled_fixture(); lm,ls,r,origin=runtime.world.local_view(model.material,state.material)
    v=np.array(ls.v); v[15]=speed; ls=runtime.chain.consistent_state(lm,ls.q,v)
    state=replace(state,material=runtime.world_hybrid.to_world(lm,ls,r,origin,state.material.q[9:13]))
    return model,state


class InventoryContactTests(unittest.TestCase):
    def test_no_contact_recovers_analytic_impulse_and_inward_identity(self):
        mass=np.diag((3.,2.)); c=np.zeros((0,2)); j=np.zeros((2,0)); na=np.zeros((0,2))
        for speed in (-2.,2.):
            for e in (0.,.3,1.):
                boundary=m.prior.Boundary(0,'empty',e)
                row=m.solve(mass,c,(speed,1.),boundary,j,na,[],0.,0.)
                old=m.prior.impact(mass,c,(speed,1.),boundary)
                np.testing.assert_allclose(row['velocity'],old['velocity'],atol=1e-14)
                self.assertAlmostEqual(row['unresolved_impact_loss'],old['unresolved_impact_loss'])

    def test_synthetic_normal_impulse_stops_or_slides_without_reversal(self):
        # Unit normal velocity is stopped; normal impulse is delta v[0].
        mass=np.eye(2); c=np.zeros((0,2)); j=np.array(((0.,),(1.,))); na=np.array(((1.,0.),))
        for tangential in (.1,1.,-.1,-1.):
            row=m.solve(mass,c,(-1.,tangential),m.prior.Boundary(0,'empty'),j,na,[1.],.3,.2)
            expected=0. if abs(tangential)<=.3 else tangential-np.sign(tangential)*.2
            np.testing.assert_allclose(row['velocity'],(0.,expected),atol=1e-12)
            self.assertGreater(row['unresolved_impact_loss'],0.)
            self.assertLess(abs(row['energy_residual']),1e-12)
            self.assertLess(row['force_residual'],1e-12)

    def test_common_inventory_and_guide_impulses_conserve_momentum(self):
        model,state=fixture(); row=m.assembled(model,state,m.prior.Boundary(15,'empty'))
        self.assertLess(abs(row['velocity'][15]),1e-10)
        self.assertGreater(min(row['fine_normal_impulses']),0.)
        self.assertGreater(row['unresolved_impact_loss'],0.)
        delta=row['mass']@(row['velocity']-row['before_velocity']); n=len(state.material.v)
        linear=delta[:3]+delta[3:6]+delta[6:9]+delta[n:n+3]
        angular=np.cross(state.material.q[:3],delta[:3])+np.cross(state.material.q[3:6],delta[3:6])+np.cross(state.material.q[6:9],delta[6:9])+delta[9:12]+np.cross(state.lower.position,delta[n:n+3])+delta[n+3:n+6]
        np.testing.assert_allclose(linear,0.,atol=1e-10); np.testing.assert_allclose(angular,0.,atol=1e-10)
        self.assertLess(row['force_residual'],1e-9)

    def test_zero_friction_matches_full_inertia_prior(self):
        model,state=fixture(); row=m.assembled(model,state,m.prior.Boundary(15,'empty'),replace(model.contact,mu_static=0.,mu_kinetic=0.))
        raw=runtime.physical.assemble(model.material,state.material,state.lower,model.body,rotors=model.rotors,speeds=state.rotor_speeds,torques=(0.,)*len(model.rotors))
        old=m.prior.impact(raw['mass'],raw['constraint'],raw['velocity'],m.prior.Boundary(15,'empty'))
        np.testing.assert_allclose(row['velocity'],old['velocity'],atol=1e-10)

    def test_adhesive_normal_and_invalid_capacity_rejected(self):
        mass=np.eye(2); c=np.zeros((0,2)); j=np.array(((0.,),(1.,)))
        with self.assertRaises(m.EnergyError): m.solve(mass,c,(-1.,1.),m.prior.Boundary(0,'empty'),j,np.array(((-1.,0.),)),[1.],.3,.2)
        with self.assertRaises(m.EnergyError): m.solve(mass,c,(-1.,1.),m.prior.Boundary(0,'empty'),j,np.array(((1.,0.),)),[1.],.1,.2)


if __name__=='__main__': unittest.main()
