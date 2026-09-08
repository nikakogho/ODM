from dataclasses import replace
import math
import unittest
from simulation.src.odm_sim import stage12a3_dynamic_cable as m


class DynamicCableTests(unittest.TestCase):
    def test_half_endpoint_masses_preserve_total_mass(self):
        for n in (2,8,32,128):
            c=m.Configuration(segments=n)
            self.assertAlmostEqual(sum(c.masses),c.density_kg_per_m*c.length_m)
            self.assertAlmostEqual(c.masses[0],c.masses[1]/2)

    def test_viscosity_scaling_preserves_series_dashpot(self):
        for n in (8,16,32):
            c=m.Configuration(segments=n)
            self.assertAlmostEqual((c.axial_viscosity_n_s/c.ds)/n,c.axial_viscosity_n_s/c.length_m)

    def test_mode_matches_independent_discrete_solution(self):
        for n in (8,16,32):
            r=m.mode_case(n)
            self.assertLess(r['maximum_final_position_error_m'],1e-9)
            self.assertLess(r['maximum_energy_residual_j'],1e-9)
            self.assertEqual(r['boundary_work_j'],0)

    def test_mode_mesh_frequency_converges_to_continuum(self):
        errors=[]
        for n in (8,16,32):
            r=m.mode_case(n)
            errors.append(abs(r['analytic_discrete_omega_rad_per_s']/r['continuum_omega_rad_per_s']-1))
        self.assertLess(errors[1]/errors[0],.26)
        self.assertLess(errors[2]/errors[1],.26)

    def test_slack_pickup_time_refinement(self):
        results=[m.pickup_case(8,dt) for dt in (.0002,.0001,.00005)]
        self.assertLess(results[-1]['maximum_energy_residual_j'],results[0]['maximum_energy_residual_j']/2)
        self.assertLess(abs(results[-1]['peak_tension_n']-results[-2]['peak_tension_n']),.02)
        for r in results:
            self.assertLess(r['maximum_momentum_residual_n_s'],1e-10)
            self.assertGreater(r['boundary_work_j'],0)
            self.assertGreater(r['dissipation_j'],0)

    def test_freefall_including_endpoint_masses(self):
        c=m.Configuration(segments=4,gravity_m_per_s2=(0.,-9.81,0.))
        def boundary(t):
            shift=(0.,-4.905*t*t,0.); speed=(0.,-9.81*t,0.)
            return ((shift,speed,c.gravity_m_per_s2),(m.vadd((.9,0.,0.),shift),speed,c.gravity_m_per_s2))
        r=m.simulate(c,[(.9*i/4,0.,0.) for i in range(1,4)],[m.ports.ZERO]*3,boundary,duration_s=.01,dt_s=.0002)
        self.assertAlmostEqual(r['final_positions_m'][0][1],-4.905*.01**2,places=14)
        self.assertLess(r['maximum_energy_residual_j'],1e-12)
        self.assertLess(r['maximum_momentum_residual_n_s'],1e-12)
        self.assertAlmostEqual(r['boundary_work_j'],0)

    def test_curved_3d_cable_work_energy_and_angular_momentum(self):
        c=m.Configuration(segments=4,gravity_m_per_s2=(0.,-2.,.5))
        def boundary(t):
            return (((.1*t,0.,0.),(.1,0.,0.),m.ports.ZERO),((1.1,.02*t,.03*t),(0.,.02,.03),m.ports.ZERO))
        p=[(.275,.05,0.),(.55,.08,.05),(.825,.04,.02)]
        r=m.simulate(c,p,[m.ports.ZERO]*3,boundary,duration_s=.02,dt_s=.0001)
        self.assertLess(r['maximum_energy_residual_j'],1e-7)
        self.assertLess(r['maximum_momentum_residual_n_s'],1e-10)
        self.assertLess(r['maximum_angular_momentum_residual_n_m_s'],1e-9)

    def test_endpoint_inertial_reaction_not_just_cable_force(self):
        c=m.Configuration(segments=4)
        boundary=lambda t:((m.ports.ZERO,m.ports.ZERO,m.ports.ZERO),((.9,0.,0.),(1.,0.,0.),(2.,0.,0.)))
        r=m.evaluate(c,0,[(.9*i/4,0.,0.) for i in range(1,4)],[m.ports.ZERO]*3,boundary)
        self.assertAlmostEqual(r['boundary_work_rate_w'],c.masses[-1]*2)

    def test_excessive_step_rejected(self):
        c=m.Configuration()
        with self.assertRaises(m.ports.EnergyError): m.simulate(c,[],[],lambda t:None,duration_s=.1,dt_s=c.maximum_dt*2)

    def test_invalid_configuration(self):
        for kwargs in ({'segments':True},{'segments':1},{'ea_n':0},{'density_kg_per_m':-1},{'axial_viscosity_n_s':-1},{'force_law':'choose'},{'gravity_m_per_s2':(0,math.nan,0)}):
            with self.subTest(kwargs=kwargs),self.assertRaises(m.ports.EnergyError): m.Configuration(**kwargs)

    def test_nonintegral_duration_rejected(self):
        with self.assertRaises(m.ports.EnergyError): m.simulate(m.Configuration(),[],[],lambda t:None,duration_s=.0011,dt_s=.0002)

    def test_wrong_state_size_rejected(self):
        c=m.Configuration(); boundary=lambda t:((m.ports.ZERO,)*3,((1.,0.,0.),m.ports.ZERO,m.ports.ZERO))
        with self.assertRaises(m.ports.EnergyError): m.evaluate(c,0,[],[],boundary)

    def test_no_human_timeline_or_hardware_authorization(self):
        r=m.mode_case()
        self.assertFalse(r['timeline_enabled']); self.assertFalse(r['hardware_predictive'])

    def test_output_stride_does_not_change_dynamics(self):
        c=m.Configuration(segments=2); boundary=lambda t:((m.ports.ZERO,)*3,((1.02,0.,0.),m.ports.ZERO,m.ports.ZERO))
        def run(stride): return m.simulate(c,[(.511,0.,0.)],[m.ports.ZERO],boundary,duration_s=.01,dt_s=.0002,sample_stride=stride)
        a,b=run(1),run(7)
        for k in ('final_positions_m','final_velocities_m_per_s','maximum_energy_residual_j','peak_tension_n'): self.assertEqual(a[k],b[k])


if __name__=='__main__': unittest.main()
