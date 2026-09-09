from dataclasses import replace
import math
import unittest
import numpy as np
from simulation.src.odm_sim import r13_positive_clutch_reference as m


class PositiveClutchReferenceTests(unittest.TestCase):
    def test_invalid_parameters_rejected(self):
        for kwargs in ({'teeth':True},{'teeth':1},{'travel_m':0.},{'normal_damping_N_s_per_m':-1.},{'flank_width_rad':1.}):
            with self.assertRaises(m.EnergyError): m.Parameters(**kwargs)

    def test_open_rotors_remain_independent(self):
        p=m.Parameters(); state=m.State(q=(.1,-.3,0.),v=(2.,-3.,0.))
        result=m.step(p,state,1e-4)
        np.testing.assert_allclose(result.q,(.1002,-.3003,0.),atol=1e-15,rtol=0)
        self.assertEqual(result.v,state.v); self.assertEqual(result.heat_J,0.)

    def test_two_retention_equilibria_without_power(self):
        p=m.Parameters()
        for x in (0.,p.travel_m):
            state=m.State(q=(0.,0.,x)); result=m.step(p,state,1e-5)
            self.assertEqual(result.q,state.q); self.assertEqual(result.v,state.v)

    def test_periodic_geometry(self):
        p=m.Parameters(); pitch=2*math.pi/p.teeth
        for phase in (.001,.015,.1):
            first=m.clearance(p,phase)
            for n in (-3,-1,1,4): np.testing.assert_allclose(m.clearance(p,phase+n*pitch),first,atol=1e-14,rtol=0)

    def test_contact_and_axial_forces_are_one_potential_gradient(self):
        p=replace(m.Parameters(),normal_damping_N_s_per_m=0.,axial_damping_N_s_per_m=0.,stop_damping_N_s_per_m=0.)
        for q in (np.array([.02,0.,.0028]),np.array([.1,0.,.0001]),np.array([0.,0.,-.0001]),np.array([0.,0.,.0031])):
            result=m.evaluate(p,q,np.zeros(3)); numerical=[]
            for i,h in enumerate((1e-7,1e-7,1e-9)):
                plus=q.copy(); minus=q.copy(); plus[i]+=h; minus[i]-=h
                numerical.append(-(m.evaluate(p,plus,np.zeros(3))['potential_J']-m.evaluate(p,minus,np.zeros(3))['potential_J'])/(2*h))
            np.testing.assert_allclose(result['force'],numerical,rtol=1e-7,atol=1e-6)

    def test_full_power_identity_random_states(self):
        p=m.Parameters(); rng=np.random.default_rng(1306)
        for _ in range(100):
            q=(rng.uniform(-.1,.1),0.,rng.uniform(-.0002,.0032)); v=rng.normal(size=3); loads=rng.normal(size=3)
            result=m.evaluate(p,q,v,loads)
            defect=np.dot(result['force'],v)+result['potential_rate_W']+result['heat_power_W']-result['external_power_W']
            self.assertLess(abs(defect),1e-9); self.assertGreaterEqual(result['heat_power_W'],0.)

    def test_static_torque_needs_corresponding_axial_retention(self):
        p=m.Parameters(); slope=p.travel_m/p.flank_width_rad; torque=1.
        phase=p.backlash_half_angle_rad+torque/(p.normal_stiffness_N_per_m*slope*slope)
        result=m.evaluate(p,(phase,0.,p.travel_m),(0.,0.,0.),(torque,-torque,torque/slope))
        np.testing.assert_allclose(result['force'],0.,atol=1e-8,rtol=0)

    def test_misalignment_blocks_axial_travel_not_angle_snap(self):
        p=m.Parameters(); q=(.1,0.,.0001); result=m.evaluate(p,q,(0.,0.,0.))
        self.assertEqual(result['allowed_overlap_m'],0.); self.assertGreater(result['contact_force_N'],0.)
        state=m.State(q=q); evolved=m.step(p,state,1e-7)
        self.assertEqual(evolved.q[:2],state.q[:2]); self.assertLess(evolved.v[2],0.)

    def test_exact_restart_and_rotary_momentum(self):
        p=m.Parameters(); state=m.State(q=(.02,0.,.0028),v=(.1,-.05,0.)); initial=p.input_inertia_kg_m2*state.v[0]+p.output_inertia_kg_m2*state.v[1]
        for _ in range(20): state=m.step(p,state,1e-7)
        saved=state
        for _ in range(20): state=m.step(p,state,1e-7)
        resumed=saved
        for _ in range(20): resumed=m.step(p,resumed,1e-7)
        self.assertEqual(state,resumed)
        self.assertAlmostEqual(p.input_inertia_kg_m2*state.v[0]+p.output_inertia_kg_m2*state.v[1],initial,places=14)

    def test_upper_stop_is_not_counted_twice(self):
        p=replace(m.Parameters(),latch_barrier_J=0.)
        overlap=1e-5; result=m.evaluate(p,(0.,0.,p.travel_m+overlap),(0.,0.,0.))
        self.assertAlmostEqual(result['force'][2],-p.normal_stiffness_N_per_m*overlap,places=9)
        self.assertAlmostEqual(result['potential_J'],.5*p.normal_stiffness_N_per_m*overlap**2,places=12)

    def test_retention_limit_is_geometry_dependent_not_torque_clipping(self):
        p=m.Parameters(); self.assertLess(m.retention_limit_Nm(p),50.)
        steep=replace(p,flank_width_rad=.005); self.assertGreater(m.retention_limit_Nm(steep),100.)
        s=.5+1/math.sqrt(12)
        force=-32*p.latch_barrier_J/p.travel_m*s*(s-1)*(2*s-1)
        self.assertAlmostEqual(force*p.travel_m/p.flank_width_rad,m.retention_limit_Nm(p),places=12)

    def test_feedback_load_uses_each_stage_state(self):
        p=m.Parameters(); state=m.State(q=(.1,0.,0.),v=(2.,0.,0.)); dt=.01
        result=m.step(p,state,dt,lambda time,q,v:(-p.input_inertia_kg_m2*v[0],0.,0.))
        expected=2*(1-dt+dt**2/2-dt**3/6+dt**4/24)
        self.assertAlmostEqual(result.v[0],expected,places=14)


if __name__=='__main__': unittest.main()
