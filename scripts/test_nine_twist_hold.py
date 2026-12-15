"""Reconstruct the frozen six-axis wrench and its analytic pose derivative."""
from cmath import rect
from itertools import product
import unittest

import numpy as np

from scripts import nine_twist_hold as study


def rotate(point,angles):
    # Positive turns in the yz, zx, then xy planes.
    p = np.array(point,dtype=float)
    for angle,i,j in zip(angles,(1,2,0),(2,0,1),strict=True):
        v = complex(p[i],p[j])*rect(1.,angle)
        p[i],p[j] = v.real,v.imag
    return p


def skew(v):
    x,y,z = v
    return np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])


def reconstruct(frozen,case,stiffness):
    origin = np.array(case['q'][:3])
    angles = case['q'][3:]
    ex,ey,ez = np.eye(3)
    axes = np.column_stack([rotate(ex,angles),rotate(ey,[0.,*angles[1:]]),ez])
    wrench = np.zeros(6)
    jac = np.zeros((6,6))
    lines,wall = [],[]

    def add(arm,force,derivative):
        # derivative is d(force)/d(world point). Moment arms are relative
        # to the moving origin, so translations affect only the force.
        turn = -skew(arm)@axes
        change = derivative@np.column_stack([np.eye(3),turn])
        wrench[:3] += force
        wrench[3:] += np.cross(arm,force)
        jac[:3] += change
        jac[3:] += skew(arm)@change
        jac[3:,3:] -= skew(force)@turn

    for eye,anchor in zip(frozen['eyes'],frozen['anchors'],strict=True):
        arm = rotate(eye,angles)
        delta = np.asarray(anchor)-origin-arm
        span = np.linalg.norm(delta)
        unit = delta/span
        tension = stiffness*max(0.,span-frozen['paidM'])
        axial = np.outer(unit,unit)
        tangent = stiffness*axial + tension/span*(np.eye(3)-axial)
        add(arm,tension*unit,-tangent if tension else np.zeros((3,3)))
        lines.append(tension*unit)

    for tip in frozen['tips']:
        arm = rotate(tip,angles)
        force = frozen['wallK']*(origin[2]+arm[2]-frozen['wallZ'])
        load = min(max(force,0.),frozen['wallCap'])
        rate = frozen['wallK'] if 0<force<frozen['wallCap'] else 0.
        add(arm,-load*ez,-rate*np.outer(ez,ez))
        wall.append(load)

    mass = frozen['totalKg']
    com = np.array(frozen['com'])+ex*case['momentKgMm']/(1000*mass)
    add(rotate(com,angles),-mass*frozen['gravity']*ey,np.zeros((3,3)))
    return wrench,jac,np.array(lines),np.array(wall)


class SyntheticContacts(unittest.TestCase):
    def test_exact_equilibrium_with_unconstrained_rotations_is_rejected(self):
        # Concurrent pulls balance gravity but no arm can generate a moment.
        f = dict(eyes=[[0.,0.,0.]]*2,anchors=[[0.,1.5,0.]]*2,
                 lineK=250.,paidM=1.,gravity=10.,totalKg=25.,com=[0.,0.,0.],
                 tips=[[0.,0.,0.]]*4,wallZ=1.,wallK=100.,wallCap=10.)
        result = study.solve(f,0.)
        np.testing.assert_array_equal(result['residual'],np.zeros(6))
        self.assertEqual(result['rank'],3)
        self.assertFalse(result['ok'])
        self.assertEqual(result['stop'],'Rank deficient local derivative')

    def test_unloaded_clamped_and_slack(self):
        # Exercise both unilateral limits independently of archive outcomes.
        f = dict(eyes=[[-.4,0.,0.],[.4,0.,0.]],anchors=[[-.4,.9,0.],[.4,1.1,0.]],
                 lineK=250.,paidM=1.,gravity=9.80665,totalKg=75.,com=[0.,.1,0.],
                 tips=[[-.2,-.2,.90],[.2,-.2,1.],[-.2,.2,1.05],[.2,.2,1.30]],
                 wallZ=1.,wallK=100.,wallCap=10.)
        actual = study.state(f,0.,np.zeros(6))
        np.testing.assert_allclose(actual['wallN'],[0.,0.,5.,10.])
        np.testing.assert_allclose(actual['pullsN'],[0.,25.])
        np.testing.assert_allclose(actual['residual'],[0.,25.-75*9.80665,-15.,-3.,1.,10.])


class TwistHold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.inputs = study.read('project/entry-inputs.json')['endpoints']
        cls.controls = {(r['kg'],r['dt']):r['trial']
                        for r in study.read('project/nine-region-motion.json')['rows']}

    def test_carried_mass_and_contact_inputs(self):
        self.assertEqual(self.data['sources'],study.sources())
        for k in ('dynamicBalance','stability','physicalFit'):
            self.assertIsNone(self.data[k])
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],
                              product((60,120),(.00025,.0005)))
        width = study.read('project/nine-lateral-split.json')
        law = study.read('simulation/scenarios/integration_i2_supported_transition_3d.json')['wall_contact']
        ratio = study.read('project/contact-entry.json')['plan']['ratio']
        for r in self.rows:
            f = r['frozen']
            run = self.controls[r['kg'],r['dt']]
            self.assertEqual(f['rawHash'],run['rawHash'])
            self.assertEqual(f['floorHash'],run['landing']['floorHash'])
            self.assertEqual(r['shape'],run['shape'])
            self.assertAlmostEqual(f['totalKg'],run['body']['totalKg'])
            self.assertEqual(f['gravity'],9.80665)
            self.assertEqual(4*f['wallK'],law['normal_stiffness']['value']*ratio)
            self.assertEqual(4*f['wallCap'],law['normal_capacity']['value'])
            self.assertTrue(run['paidRangeM'][0]<=f['paidM']<=run['paidRangeM'][1])
            for key,half in [('eyes','eyeHalfM'),('anchors','anchorHalfM')]:
                left,right = np.array(f[key])
                np.testing.assert_allclose(left*[-1,1,1],right,rtol=0,atol=1e-10)
                self.assertAlmostEqual(right[0],width[half])
            self.assertEqual(len(f['tips']),4)
            for x,y,z in f['tips']:
                self.assertAlmostEqual(abs(x),width['wallHalfM'])

    def test_reflection(self):
        moment = study.read('project/nine-lateral.json')['lateralKgMm']
        for r in self.rows:
            zero,pos,neg = r['cases']
            np.testing.assert_allclose([v['momentKgMm'] for v in r['cases']],[0,moment,-moment],
                                       rtol=0,atol=1e-10)
            # Reflection in x flips the y and z angular components.
            for one,other in [(zero,zero),(pos,neg)]:
                self.assertEqual(one['ok'],other['ok'])
                self.assertEqual(one['stop'],other['stop'])
                np.testing.assert_allclose(np.array(one['q'])*[-1,1,1,1,-1,-1],other['q'],
                                           rtol=0,atol=1e-9)
                np.testing.assert_allclose(np.array(one['linesN'])*[-1,1,1],other['linesN'][::-1],
                                           rtol=0,atol=1e-6)
                for key in ('upperGravityNm','upperSpringNm','extraConstraintNm'):
                    np.testing.assert_allclose(np.array(one['joint'][key])*[1,-1,-1],other['joint'][key],
                                               rtol=0,atol=1e-7)
                tips = np.array(r['frozen']['tips'])
                for i,point in enumerate(tips):
                    j = np.argmin(np.linalg.norm(tips-point*[-1,1,1],axis=1))
                    np.testing.assert_allclose(tips[j],point*[-1,1,1],atol=1e-10,rtol=0)
                    self.assertAlmostEqual(one['wallN'][i],other['wallN'][j],delta=1e-7)

    def test_internal_spring_torque(self):
        models = study.read('project/posture-path.json')['cases']
        for r in self.rows:
            f = r['frozen']
            model, = [p['model'] for p in models if (p['profile'],p['kg'])==(r['shape'],r['kg'])]
            self.assertEqual(f['spring'],model['spring'])
            self.assertLess(abs(f['jointDeltaRad']),model['limit'])
            body = self.controls[r['kg'],r['dt']]['body']
            upper = body['upperKg']
            self.assertAlmostEqual(f['upperMass'],upper)
            lower_arm = -rotate(body['lowerCentre'],[f['lowerRad'],0.,0.])
            upper_arm = rotate(body['upperCentre'],[f['lowerRad']+f['jointDeltaRad'],0.,0.])
            np.testing.assert_allclose(f['upperArm'],upper_arm,atol=1e-10,rtol=0)
            com = f['joint']+(upper*upper_arm+body['lowerKg']*lower_arm)/body['totalKg']
            np.testing.assert_allclose(f['com'],com,atol=1e-10,rtol=0)
            for case in r['cases']:
                q,joint = case['q'],case['joint']
                arm = np.array(f['upperArm'])
                arm[0] += case['momentKgMm']/(1000*upper)
                x,_,z = rotate(arm,q[3:])
                gravity = upper*f['gravity']*np.array([z,0.,-x])
                spring = rotate([-f['spring']*f['jointDeltaRad'],0.,0.],q[3:])
                np.testing.assert_allclose(joint['upperGravityNm'],gravity,atol=1e-10,rtol=0)
                np.testing.assert_allclose(joint['upperSpringNm'],spring,atol=1e-10,rtol=0)
                np.testing.assert_allclose(joint['extraConstraintNm'],-gravity-spring,atol=1e-10,rtol=0)
                required = max(abs(gravity+spring))
                self.assertAlmostEqual(joint['maxAbsNm'],required)
                self.assertEqual(joint['springOnlyOk'],required<=self.data['tolerance'])

    def test_reactions_residual_and_rank(self):
        for r in self.rows:
            f = r['frozen']
            cable = self.inputs[str(r['kg'])]['cable']
            stiffness = 1/(f['paidM']/cable['ea_n']+1/cable['termination_stiffness_n_per_m'])
            self.assertAlmostEqual(stiffness,f['lineK'])
            for case in r['cases']:
                with self.subTest(kg=r['kg'],dt=r['dt'],bias=case['momentKgMm']):
                    residual,jac,lines,wall = reconstruct(f,case,stiffness)
                    np.testing.assert_allclose(lines,case['linesN'],atol=1e-7,rtol=0)
                    np.testing.assert_allclose(wall,case['wallN'],atol=1e-7,rtol=0)
                    np.testing.assert_allclose(residual,case['residual'],atol=1e-7,rtol=0)
                    np.testing.assert_allclose(np.linalg.norm(lines,axis=1),case['pullsN'],
                                               atol=1e-7,rtol=0)
                    for normal,depth in zip(wall,case['contactDepthM'],strict=True):
                        self.assertAlmostEqual(normal,min(f['wallCap'],f['wallK']*max(0,depth)))
                    self.assertTrue(np.all(lines[:,1:]>0))
                    self.assertTrue(np.all((wall>=0)&(wall<f['wallCap'])))
                    if case['ok']:
                        self.assertIsNone(case['stop'])
                        self.assertGreater(min(wall),0)
                        self.assertEqual(case['rank'],6)
                        self.assertLess(np.max(np.abs(residual)),1e-7)
                    else:
                        self.assertTrue(case['stop'])
                    singular = np.linalg.svd(jac,compute_uv=False)
                    self.assertEqual(case['rank'],int(sum(singular>singular[0]*1e-10)))
                    np.testing.assert_allclose(singular,case['singular'],rtol=1e-6,atol=1e-7)


if __name__=='__main__':
    unittest.main()
