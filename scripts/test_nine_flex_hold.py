"""Rebuild nine static balances using the multibody model's joint torque."""
from itertools import product
from math import cos, sin
from types import SimpleNamespace
import unittest

import numpy as np

from scripts import nine_flex_hold as study, test_nine_twist_hold as fixed
from simulation.src.odm_sim import stage08a_multibody_3d as body3d


def joint_law():
    law = study.read('simulation/scenarios/stage_08a_multibody_3d.json')['ball_joint']
    return SimpleNamespace(
        joint_stiffness_local_n_m_per_rad=law['relative_rotation_stiffness_local']['value'],
        joint_damping_local_n_m_s_per_rad=law['relative_rotation_damping_local']['value'],
        joint_limit_local_rad=law['relative_soft_limit_local']['value'],
        joint_limit_stiffness_local_n_m_per_rad=law['limit_stiffness_local']['value'],
        joint_limit_damping_local_n_m_s_per_rad=law['limit_damping_local']['value'])


def reconstruct(frozen,body,law,bias,q):
    # Compare the archive's three rotation-vector components with the
    # relative rotation seen by the existing quaternion-based kernel.
    axis = body3d.quat_from_axis_angle
    mul = body3d.quat_mul
    ex,ey,ez = np.eye(3)
    pitch,yaw,roll = q[3:6]
    base = mul(axis(ez,roll),mul(axis(ey,yaw),axis(ex,pitch)))
    lower = mul(base,axis(ex,frozen['lowerRad']))
    vector = np.array(q[6:])+frozen['jointDeltaRad']*ex
    upper = mul(lower,axis(vector,np.linalg.norm(vector)))
    relative,_,spring,_ = body3d._joint_rotation(law,lower,upper,(0.,)*3,(0.,)*3)

    # Recover both centres from the upstream simulation's local offsets,
    # assigning the entire first moment to the upper body.
    mass = body['upperKg']
    offset = np.asarray(body['upperCentre'])+bias/1000/mass*ex
    arm = np.array(body3d.rotate(upper,offset))
    bottom = np.array(body3d.rotate(lower,body['lowerCentre']))
    joint = np.array(body3d.rotate(base,frozen['joint']))
    com = joint+(arm*mass-bottom*body['lowerKg'])/body['totalKg']
    g = -frozen['gravity']*ey
    gravity = np.cross(arm,mass*g)
    # Remove the rigid body's gravity arm, then add the articulated one.
    case = dict(q=q[:6],momentKgMm=0.)
    wrench,_,lines,wall = fixed.reconstruct(dict(frozen,com=[0.,0.,0.]),case,frozen['lineK'])
    wrench[3:] += np.cross(com,body['totalKg']*g)
    return dict(residual=np.r_[wrench,gravity+spring],jointVectorRad=relative,
                upperSpringNm=spring,upperGravityNm=gravity,updatedUpperArmM=arm,
                updatedComM=com,linesN=lines,wallN=wall)


class FlexHold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.law = joint_law()
        cls.reference = {(r['kg'],r['dt']):r for r in study.read('project/nine-twist-hold.json')['rows']}
        cls.bodies = {(r['kg'],r['dt']):r['trial']['body']
                      for r in study.read('project/nine-region-motion.json')['rows']}

    def test_held_pose_matches_world_coordinates(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['jointStiffness'],self.law.joint_stiffness_local_n_m_per_rad)
        self.assertEqual(self.data['jointLimitRad'],self.law.joint_limit_local_rad)
        for key in ('physicalFit','dynamicBalance','stability'):
            self.assertIsNone(self.data[key])
        samples = {(r['kg'],r['dt']):r for r in study.read('project/nine-hold-state.json')['rows']}
        posture = study.read('project/posture-path.json')['cases']
        for r in self.rows:
            key = r['kg'],r['dt']
            f,b = r['frozen'],self.bodies[key]
            trial = samples[key]
            old = self.reference[key]['frozen']
            for field in ('rawHash','floorHash'):
                self.assertEqual(f[field],trial[field])
                self.assertEqual(f[field],old[field])
            top = trial['samples']['top']
            self.assertAlmostEqual(top['tick']*r['dt'],12.)
            self.assertEqual(top['floorN'],0)
            self.assertEqual(top['paidM'],f['paidM'])
            y,z,lower,upper = top['q']
            self.assertAlmostEqual(lower,f['lowerRad'],places=11)
            self.assertAlmostEqual(upper-lower,f['jointDeltaRad'],places=11)
            model, = [v['model'] for v in posture if (v['kg'],v['profile'])==(r['kg'],r['shape'])]
            joint = np.array([0.,y,z])+fixed.rotate(b['lowerCentre'],[lower,0.,0.])
            eyes = joint-f['joint']
            np.testing.assert_allclose(eyes,f['originM'],rtol=0,atol=1e-10)
            self.assertAlmostEqual(f['depthCorrectionM'],f['wallZ']-old['wallZ'],places=12)
            self.assertAlmostEqual(eyes[2]+f['wallZ'],model['wall'],places=10)
            for anchor in f['anchors']:
                np.testing.assert_allclose(eyes[1:]+anchor[1:],model['anchor'],atol=1e-10,rtol=0)
            self.assertAlmostEqual(eyes[1]+f['com'][1],top['comY'],places=10)
            self.assertEqual(f['eyes'],old['eyes'])
            self.assertEqual(f['wallK'],old['wallK'])
            self.assertEqual(f['wallCap'],old['wallCap'])

    def test_elastic_virtual_work_and_locked_residual(self):
        # Independent of the kernel. Infinitesimal changes in relative rotation
        # coordinates have a different basis from spatial angular velocities.
        stiffness = self.law.joint_stiffness_local_n_m_per_rad
        for r in self.rows:
            locked = self.reference[r['kg'],r['dt']]['cases']
            for case,old in zip(r['cases'],locked,strict=True):
                expected = np.r_[old['residual'],-np.asarray(old['joint']['extraConstraintNm'])]
                np.testing.assert_allclose(case['lockedResidual'],expected,rtol=0,atol=1e-9)
                q = case['q']
                a = [q[3]+r['frozen']['lowerRad'],q[4],q[5]]
                lower = np.column_stack([fixed.rotate(v,a) for v in np.eye(3)])
                w = np.asarray(case['jointVectorRad'])
                theta = np.linalg.norm(w)
                axis = fixed.skew(w/theta)
                tangent = np.eye(3)+(1-cos(theta))/theta*axis+(1-sin(theta)/theta)*(axis@axis)
                gradient = -(lower@tangent).T@case['upperSpringNm']
                np.testing.assert_allclose(gradient,w*stiffness,atol=1e-10,rtol=0)

    def test_wall_pressure_centre(self):
        law = study.read('simulation/scenarios/integration_i2_supported_transition_3d.json')['wall_contact']
        limits = [law[k]['value'] for k in ('contact_half_width','contact_half_height')]
        for r in self.rows:
            f = r['frozen']
            for case in r['cases']:
                normals = np.asarray(case['wallN'])
                arms = [fixed.rotate(tip,case['q'][3:6]) for tip in f['tips']]
                centre = normals@np.array(arms)/sum(normals)
                offset = centre[:2]-case['updatedComM'][:2]
                usage = max(max(abs(offset)/limits),max(normals)/f['wallCap'])
                np.testing.assert_allclose(offset,case['wallCentre']['offsetXY'],atol=1e-10,rtol=0)
                self.assertAlmostEqual(usage,case['wallCentre']['usage'])
                self.assertLess(usage,1.)

    def test_matches_quaternion_kernel(self):
        for r in self.rows:
            f = r['frozen']
            body = self.bodies[r['kg'],r['dt']]
            for case in r['cases']:
                bias = case['momentKgMm']
                with self.subTest(kg=r['kg'],dt=r['dt'],bias=bias):
                    q = np.asarray(case['q'])
                    expected = reconstruct(f,body,self.law,bias,q)
                    for k,value in expected.items():
                        np.testing.assert_allclose(case[k],value,rtol=0,atol=1e-8,err_msg=k)
                    self.assertTrue(np.all(np.abs(expected['jointVectorRad'])<self.law.joint_limit_local_rad))
                    if case['ok']:
                        self.assertEqual(case['rank'],9)
                        self.assertIsNone(case['stop'])
                        self.assertLess(np.max(np.abs(expected['residual'])),1e-7)
                        self.assertTrue(np.all((expected['wallN']>0)&(expected['wallN']<f['wallCap'])))
                    else:
                        self.assertTrue(case['stop'])

    def test_segment_forces_and_moment_translation(self):
        for r in self.rows:
            body = self.bodies[r['kg'],r['dt']]
            for case in r['cases']:
                segments = case['segments']
                upward = np.array([0.,r['frozen']['gravity'],0.])
                np.testing.assert_allclose(segments['onUpperN'],body['upperKg']*upward,
                                           rtol=0,atol=1e-10)
                # Translate the total external moment from the eye midpoint
                # to the joint. Internal forces and couples cancel there.
                joint = fixed.rotate(r['frozen']['joint'],case['q'][3:6])
                force,moment,upper = np.split(np.array(case['residual']),3)
                at_joint = moment-np.cross(joint,force)
                np.testing.assert_allclose(segments['lowerForceN'],force,atol=1e-10,rtol=0)
                np.testing.assert_allclose(segments['upperMomentNm'],upper,atol=1e-10,rtol=0)
                np.testing.assert_allclose(segments['lowerMomentNm'],at_joint-upper,atol=1e-10,rtol=0)
                self.assertTrue(segments['ok'])

    def test_independent_local_rank(self):
        h = 2.5e-6
        for r in self.rows:
            f = r['frozen']
            body = self.bodies[r['kg'],r['dt']]
            for case in r['cases']:
                q = np.asarray(case['q'])
                def error(x):
                    return reconstruct(f,body,self.law,case['momentKgMm'],x)['residual']
                columns = [(error(q+v)-error(q-v))/(2*h) for v in np.eye(9)*h]
                singular = np.linalg.svd(np.column_stack(columns),compute_uv=False)
                self.assertEqual(case['rank'],int(sum(singular>singular[0]*1e-10)))
                np.testing.assert_allclose(case['singular'],singular,rtol=1e-6,atol=1e-7)

    def test_reflection(self):
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],product((60,120),(.00025,.0005)))
        for r in self.rows:
            centered,pos,neg = r['cases']
            np.testing.assert_allclose([v['momentKgMm'] for v in r['cases']],[0.,65.8,-65.8])
            for a,b in ((centered,centered),(pos,neg)):
                self.assertEqual(a['ok'],b['ok'])
                signs = [-1,1,1,1,-1,-1,1,-1,-1]
                np.testing.assert_allclose(np.array(a['q'])*signs,b['q'],rtol=0,atol=1e-9)
                for key in ('jointVectorRad','upperSpringNm','upperGravityNm'):
                    np.testing.assert_allclose(np.array(a[key])*[1,-1,-1],b[key],rtol=0,atol=1e-7)
                np.testing.assert_allclose(np.array(a['linesN'])*[-1,1,1],b['linesN'][::-1],
                                           rtol=0,atol=1e-6)
                np.testing.assert_allclose(np.reshape(a['wallN'],(2,2))[:,::-1],
                                           np.reshape(b['wallN'],(2,2)),rtol=0,atol=1e-7)


if __name__=='__main__':
    unittest.main()
