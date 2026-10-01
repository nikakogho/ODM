import copy,json,unittest
import numpy as np
from work import n11_light_suspension as design,n11_light_tangent_balance as tangent,n11_light_arm_beam as beam,n11_arm_strap_sensitivity as sensitivity


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original,cls.geometry=design.build(.5,(.08,0.,-.1),eye_y=-.15,crossed=True,stagger=.1)
        cls.detail=json.loads(tangent.route.DETAIL.read_bytes());cls.c,cls.r=tangent.solve(cls.original,cls.detail)

    def test_actual_tangent_balance_and_unchanged_total_mass(self):
        self.assertTrue(self.r['passed']);self.assertLess(self.r['route']['external_moment_norm_Nm'],1e-6)
        self.assertAlmostEqual(design.heavy.payload(self.original)[0],design.heavy.payload(self.c)[0],places=10)
        self.assertGreater(self.r['direction_change_deg'],3.)
        self.assertLess(max(abs(self.r['body_acceleration'])),1e-7)
        self.assertEqual(self.r['fixed_coordinates'],[7,8,9]);self.assertTrue(self.r['swivel_frozen'])
        self.assertFalse(self.r['actual_guide_contact_qualified']);self.assertFalse(self.r['hardware_qualified'])

    def test_reconstructed_curve_has_tangent_and_radius(self):
        r=self.r['route'];arc=np.array(r['arc']);center=np.array(r['center']);N=np.array(r['axis']);b=np.array(r['outgoing'])
        np.testing.assert_allclose(np.linalg.norm(arc-center,axis=1),r['radius_m'],atol=1e-12)
        np.testing.assert_allclose(np.cross(N,(arc[-1]-center)/r['radius_m']),b,atol=1e-10)
        np.testing.assert_allclose(arc[0],self.detail['swivel']['pivot_assembly_m'],atol=1e-12)

    def test_preload_is_realized_by_spring_lengths_not_added_force(self):
        T=[]
        for s in self.c['straps']:
            distance=np.linalg.norm(np.array(s['chassis_assembly_m'])-(np.array(self.c['person']['center_assembly_m'])+s['person_local_m']))
            T.append(s['stiffness_N_m']*(distance-s['rest_m']))
        np.testing.assert_allclose(T,self.r['solution']['tensions_n'],atol=1e-8)
        self.assertGreaterEqual(min(T),25.-1e-8);self.assertLess(max(T),1000.)
        self.assertLess(self.r['solution']['residual_6d_norm'],1e-7)

    def test_unbounded_energy_allocation_retains_slack_control(self):
        _,r=tangent.solve(self.original,self.detail,minimum_tension_N=0.)
        self.assertTrue(r['checks']['external_moment']);self.assertTrue(r['checks']['wrench_solution'])
        self.assertFalse(r['checks']['positive_straps']);self.assertFalse(r['passed'])

    def test_mass_moves_only_for_declared_swivel_components(self):
        names=set(self.detail['swivel']['components']);before={p['name']:p for p in self.original['package']['components']}
        for p in self.c['package']['components']:
            if p['name'] not in names:self.assertEqual(p,before[p['name']])
            else:self.assertEqual(p['mass_kg'],before[p['name']]['mass_kg'])
        self.assertEqual(self.c['person'],self.original['person'])

    def test_changed_clearance_is_checked(self):
        self.assertTrue(self.r['checks']['body_margin']);self.assertEqual(self.r['changed_component_hits'],[])
        broken=copy.deepcopy(self.original)
        part=next(p for p in broken['package']['components'] if p['name']=='left_yoke_minus')
        # A gross envelope must fail, not be ignored as an intended guide interface.
        part['dimensions_m']=[2.,2.,2.];design.heavy.refresh(broken)
        _,r=tangent.solve(broken,self.detail)
        self.assertFalse(r['passed']);self.assertFalse(r['checks']['body_margin'])

    def test_thin_arms_retained_as_failed_stiffness_reference(self):
        r=beam.assess(self.c,self.r,self.geometry)
        self.assertTrue(r['calculation_passed']);self.assertFalse(r['complete_frame_qualified'])
        self.assertGreater(r['maxima']['1.0']['maximum_displacement_m'],.1)
        for key in ('maximum_von_mises_pa','maximum_displacement_m'):
            self.assertAlmostEqual(r['maxima']['3.0'][key]/r['maxima']['1.0'][key],3.,places=9)
        self.assertTrue(all(np.linalg.norm(arm['moment_into_old_frame_at_root_Nm'])>0 for arm in r['arms']))

    def test_bad_preload_and_bad_section_rejected(self):
        for preload in (-1.,float('nan'),101.):
            with self.assertRaises(ValueError):tangent.solve(self.original,self.detail,preload)
        for kw in (dict(width=float('nan')),dict(wall=0.),dict(width=.1),dict(width=.02,wall=.02)):
            with self.assertRaises(ValueError):design.build(**kw)

    def test_zero_deflection_recovers_static_wrench(self):
        b=beam.assess(self.c,self.r,self.geometry)
        for arm in b['arms']:
            arm['cases']['1.0']['displacements']=[0.]*len(arm['cases']['1.0']['displacements'])
        r=sensitivity.evaluate(self.c,self.r,b)
        self.assertLess(r['maximum_tension_change_N'],1e-8)
        self.assertLess(np.linalg.norm(r['person_force_residual_N']),1e-8)
        self.assertLess(np.linalg.norm(r['person_moment_residual_Nm']),1e-8)

    def test_one_pass_deflection_demonstrates_coupling_not_equilibrium(self):
        r=sensitivity.evaluate(self.c,self.r,beam.assess(self.c,self.r,self.geometry))
        self.assertEqual(r['slack_branches'],list(range(8)))
        self.assertGreater(np.linalg.norm(r['person_force_residual_N']),1000.)
        self.assertFalse(r['equilibrium_or_failure_prediction'])

    def test_missing_eye_displacement_fails_closed(self):
        b=beam.assess(self.c,self.r,self.geometry);b['arms']=b['arms'][1:]
        with self.assertRaises(ValueError):sensitivity.evaluate(self.c,self.r,b)


if __name__=='__main__':unittest.main()
