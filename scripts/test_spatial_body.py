"""Independent mechanics checks for the isolated upper inertia extension."""
from types import SimpleNamespace
import unittest

import numpy as np

from scripts import spatial_body as m, spatial_sweep as sweep, spatial_wall as wall

V = m.V


class BodyTest(unittest.TestCase):
    def test_parallel_axis(self):
        # Two irregular clusters. Recompute directly from all original point masses.
        xyz = np.array([[1.,2.,3.],[-2.,1.,1.],[1.,1.,-1.],[-1.,2.,0.],
                        [3.,1.,0.],[1.,3.,4.],[0.,5.,0.],[4.,2.,1.]])
        weights = np.arange(1,9)
        def direct(s):
            w = weights[s]
            c = np.average(xyz[s],axis=0,weights=w)
            tensor = sum(mass*(np.dot(v,v)*np.eye(3)-np.outer(v,v))
                         for mass,v in zip(w,xyz[s]-c,strict=True))
            return w.sum(),c,tensor
        _,c,t = direct(slice(None))
        actual = m.combine(*direct(slice(4)),*direct(slice(4,None)))
        np.testing.assert_allclose(actual[0],c)
        np.testing.assert_allclose(actual[1],t)
        for bad in (np.diag([1.,1.,3.]),np.diag([0.,1.,1.]),np.ones((3,3))*np.nan):
            with self.assertRaises(ValueError):
                m.validate_tensor(bad)

    def test_kernel(self):
        # Verify Newton and Euler residuals in a rotated frame with nonzero spin.
        # Deliberately excite all products of inertia, even those zero by symmetry.
        matrix = np.array([[6.,.5,-.31],[.5,7.,-.8],[-.31,-.8,6.6]])
        tag = tuple(np.diag(matrix).tolist())
        s = SimpleNamespace(lower_mass_kg=45.,upper_mass_kg=56.,total_mass_kg=101.,
            lower_com_to_joint_local_m=(0.,.3,0.),joint_to_upper_com_local_m=(.02,.28,-.13),
            upper_inertia_local_kg_m2=tag,lower_inertia_local_kg_m2=(4.,5.,6.),
            joint_stiffness_local_n_m_per_rad=(10.,15.,20.),joint_damping_local_n_m_s_per_rad=(5.,5.,5.),
            joint_limit_local_rad=(1.,1.,1.),baumgarte_frequency_rad_per_s=10.,
            baumgarte_damping_ratio=1.)
        q = V.quat_from_axis_angle(V.unit((.6,.5,-.5)),.63)
        rotation = np.array(V.quat_matrix(q))
        w = np.array([1.,-2.,.8])
        l,u = (rotation@v for v in (s.lower_com_to_joint_local_m,s.joint_to_upper_com_local_m))
        y = V._pack(tuple(-l),q,tuple(-np.cross(w,l)),tuple(w),tuple(u),q,tuple(np.cross(w,u)),tuple(w))
        forces = np.array([[35.,-70.,121.],[3.,16.,50.]])
        torques = np.array([[3.,10.,-7.],[-1.,4.,12.]])
        def derivative():
            return V.body_derivative(s,y,lower_force_n=tuple(forces[0]),upper_force_n=tuple(forces[1]),
                lower_torque_n_m=tuple(torques[0]),upper_torque_n_m=tuple(torques[1]),
                air_drag_enabled=False,gravity_enabled=False)
        original = derivative()
        with m.tensor_scope(tag,matrix) as counts:
            result = derivative()
            self.assertGreater(min(counts),0)
        self.assertEqual(original,derivative())
        self.assertGreater(np.linalg.norm(np.subtract(original.derivative,result.derivative)),.01)
        joint = np.array(result.joint_force_on_lower_n)
        a = np.array([result.derivative[7:10],result.derivative[20:23]])
        alpha = np.array([result.derivative[10:13],result.derivative[23:26]])
        joints = []
        for i,(r,local,mass,force) in enumerate(((l,np.diag([4.,5.,6.]),45.,joint),(-u,matrix,56.,-joint))):
            I = rotation@local@rotation.T
            np.testing.assert_allclose(mass*a[i],forces[i]+force,atol=1e-10)
            np.testing.assert_allclose(I@alpha[i]+np.cross(w,I@w),torques[i]+np.cross(r,force),atol=1e-10)
            joints.append(a[i]+np.cross(alpha[i],r)+np.cross(w,np.cross(w,r)))
        np.testing.assert_allclose(*joints,atol=1e-10)

    def test_wall_position_and_velocity(self):
        offset = (.01,.02,-.1)
        q = V.quat_from_axis_angle((1.,0.,0.),.5)
        w = (.9,-1.,2.)
        arm = V.rotate(q,offset)
        k = dict(com=V.add((1.,2.,3.),arm),com_v=V.add((4.,5.,6.),V.cross(w,arm)),wu=w,qu=q)
        result = wall.reference_kin(k,offset)
        np.testing.assert_allclose(result['com'],[1,2,3],atol=1e-12)
        np.testing.assert_allclose(result['com_v'],[4,5,6],atol=1e-12)

    def test_energy(self):
        a = np.array([[5.,0.,0.],[0.,4.,1.],[0.,1.,4.]])
        self.assertAlmostEqual(sweep.discrepancy(a),.25)
        self.assertAlmostEqual(sweep.discrepancy(np.diag([2.,3.,4.])),0.)

    def test_start_controls_and_failures(self):
        from scripts import spatial_report as report
        data = m.read('project/spatial-start.json')
        self.assertEqual(data['sources'],report.hashes())
        self.assertEqual(data['plans'],[wall.start.PLAN,wall.PLAN])
        pair, = [r['summary']['row_audit']['local_tips_m'] for r in
                 m.read('work/contact-rows-v1/summary.json')['rows'] if r['kg']==90 and r['dt_s']==.0005]
        self.assertEqual(m.b.digest(pair),data['pairHash'])
        grid = [(*key,'original') for key in wall.start.grid()]+wall.grid()
        self.assertCountEqual([(v['kg'],v['origin'],v['dt'],v['mode']) for v in data['rows']],grid)
        controls = []
        for v in data['rows']:
            self.assertIsNone(v['error'])
            self.assertEqual(v['ready'],all(v['gates'].values()))
            self.assertEqual(v['ready'],v['origin']=='control' or v['mode']=='inertiaOnly')
            if v['origin']=='control':
                self.assertTrue(v['controlMatch'])
                old, = [p for p in m.read('project/segment-results.json')['rows'] if p['kg']==v['kg']
                       and p['sign']==0 and p['dt_s']==.0005 and p['assignment']=='boxes']
                self.assertEqual(v['initialization'],old['initialization_hash'])
                self.assertEqual(v['settingHash'],old['setting_hash'])
                controls.append(report.fixed_lower(v['kg'],v,pair,data['profile']))
            else:
                self.assertGreater(min(v['calls']),0)
                _,expected = m.uniform(m.configuration(v['kg']),data['profile'],v['origin'])
                np.testing.assert_allclose(expected,v['spatial']['upperTensor'],rtol=1e-12)
                if v['mode']=='fixedGeometry':
                    before,after = v['wall']['initialDepthMm']
                    self.assertLess(before,0)
                    self.assertAlmostEqual(after,5.581094,places=5)
                    self.assertGreater(v['wall']['unloaded'],0)
                    self.assertTrue(v['gates']['joint_gap'])
                    self.assertFalse(v['gates']['angular_speed'])
        for item,expected in zip(data['static'],controls,strict=True):
            for a,b in zip(item['comparisons'],expected['comparisons'],strict=True):
                self.assertEqual(a,b)
                self.assertEqual(a['bothCompressive'],a['origin']=='control')
                self.assertEqual(a['beyondSoftLimit'],a['origin']!='control')

    def test_rebuild(self):
        data = sweep.report()
        self.assertEqual(data,m.read('project/spatial-sweep.json'))
        self.assertEqual(len(data['rows']),14)
        for row in data['rows']:
            self.assertEqual(row['looseNonDiagonal'],4224)
            self.assertLess(row['uniformBodyShiftMm'][2],0)
            self.assertLess(row['looseRearMm'][0],-row['uniformUpperShiftMm'][2])
            self.assertGreater(row['looseRearMm'][1],-row['uniformUpperShiftMm'][2])
