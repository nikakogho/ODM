"""Independent Newton–Euler and energy checks for the suspended perturbations."""
from itertools import product
import unittest

import numpy as np

from scripts import nine_hold_decay as study, test_nine_flex_hold as flex
from scripts.test_nine_twist_hold import skew
from simulation.src.odm_sim import stage08a_multibody_3d as body
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port


def independent(y,p,cable,law):
    # Two independent centre accelerations, two angular accelerations and
    # a three-component joint force on the lower body. Enforce the common
    # acceleration at the joint as three additional equations.
    j,ql,qu,v,wl,wu = np.split(y,[3,7,11,14,17])
    RL,RU = (np.array(body.quat_matrix(q)) for q in (ql,qu))
    left,right = RL@p['rL'],RU@p['rU']
    IL,IU = RL@p['IL']@RL.T,RU@p['IU']@RU.T
    lower,upper = p['mL'],p['mU']
    vl,vu = v+np.cross(wl,left),v+np.cross(wu,right)
    g = np.array([0.,-p['g'],0.])
    fl,fu = lower*g-p['drag']*vl,upper*g-p['drag']*vu
    relative,_,spring,joint_loss = body._joint_rotation(law,ql,qu,wl,wu)
    tl,tu = -np.array(spring),np.array(spring)
    energy = .5*(lower*(vl@vl)+upper*(vu@vu)+wl@IL@wl+wu@IU@wu)
    energy -= g@(lower*(j+left)+upper*(j+right))
    energy += .5*np.dot(law.joint_stiffness_local_n_m_per_rad,np.square(relative))
    line_loss = wall_loss = 0.
    pulls,wall = [],[]
    for eye,end in zip(p['eyes'],p['anchors'],strict=True):
        arm = RL@eye
        delta = end-j-arm
        length = np.linalg.norm(delta)
        unit = delta/length
        velocity = v+np.cross(wl,arm)
        law_line = cable_energy_port(p['paidM'],float(length),float(-velocity@unit),0.,
                                     cable['ea_n'],cable['termination_stiffness_n_per_m'],
                                     cable['damping_n_s_per_m'],cable['termination_damping_n_s_per_m'])
        tension = law_line['tension_n']
        pulls.append(tension)
        energy += law_line['stored_energy_j']
        line_loss += law_line['damping_power_w']
        fl += tension*unit
        tl += np.cross(arm-left,tension*unit)
    for tip in p['tips']:
        arm = RL@tip
        depth = max(0.,j[2]+arm[2]-p['wallZ'])
        rate = max(0.,(v+np.cross(wl,arm))[2]) if depth else 0.
        load = min(p['wallCap'],p['wallK']*depth+p['wallC']*rate)
        wall.append(load)
        force = np.array([0.,0.,-load])
        fl += force
        tl += np.cross(arm-left,force)
        energy += .5*p['wallK']*depth**2
        wall_loss += p['wallC']*rate**2
    drag_loss = p['drag']*(vl@vl+vu@vu)
    eye,zero = np.eye(3),np.zeros((3,3))
    matrix = np.block([
        [lower*eye,zero,zero,zero,-eye],
        [zero,upper*eye,zero,zero,eye],
        [zero,zero,IL,zero,skew(left)],
        [zero,zero,zero,IU,-skew(right)],
        [eye,-eye,skew(left),-skew(right),zero]])
    cl = np.cross(wl,np.cross(wl,left))
    cu = np.cross(wu,np.cross(wu,right))
    target = np.r_[fl,fu,tl-np.cross(wl,IL@wl),tu-np.cross(wu,IU@wu),cl-cu]
    al,au,alpha,beta,_ = np.split(np.linalg.solve(matrix,target),5)
    acceleration = al-np.cross(alpha,left)-cl
    np.testing.assert_allclose(acceleration,au-np.cross(beta,right)-cu,atol=1e-10,rtol=0)
    derivative = np.r_[v,body.quat_derivative_world(ql,wl),body.quat_derivative_world(qu,wu),
                       acceleration,alpha,beta]
    return derivative,energy,[line_loss,wall_loss,joint_loss,drag_loss],min(pulls),min(wall)


class Instantaneous(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.holds = study.read('project/nine-flex-hold.json')['rows']
        cls.tensors = {(r['kg'],r['dt']):r for r in study.read('project/nine-region-tensor.json')['rows']
                       if r['cellsPerSide']==881}
        cls.inputs = study.read('project/entry-inputs.json')['endpoints']
        cls.law = flex.joint_law()

    def test_motion_derivative_and_dissipation(self):
        for row in self.holds:
            kg,dt = row['kg'],row['dt']
            cable = self.inputs[str(kg)]['cable']
            for case in row['cases']:
                y,p = study.setup(row,case)
                packed = study.pack(p)
                tensor = self.tensors[kg,dt]
                np.testing.assert_allclose(p['IL'],tensor['localKgM2'],atol=1e-11,rtol=0)
                np.testing.assert_allclose(p['rL'],tensor['lowerLocalM'],atol=1e-11,rtol=0)
                self.assertEqual(p['wallC'],500.)
                self.assertEqual(p['drag'],0.)
                self.assertEqual(p['paidM'],row['frozen']['paidM'])
                self.assertAlmostEqual(p['mL']+p['mU'],row['frozen']['totalKg'])
                rest,initial = study.rhs(y,packed)
                self.assertLess(np.max(abs(rest)),1e-7)
                self.assertAlmostEqual(initial[1],0.)
                _,potential,_,_,_ = independent(y,p,cable,self.law)
                for sign in (-1,1):
                    with self.subTest(kg=kg,dt=dt,bias=case['momentKgMm'],sign=sign):
                        state = y.copy()
                        state[:3] += sign*np.array([3.,-4.,1.])*1.e-5
                        for offset,axis in ((3,[3.,2.,-1.]),(7,[-8.,12.,7.])):
                            q = state[offset:offset+4]
                            q[:] += body.quat_derivative_world(q,sign*np.array(axis)*1.e-4)
                            q[:] /= np.linalg.norm(q)
                        state[11:] = sign*np.array([6.,-3.,1.,15.,-11.,9.,-27.,17.,-12.])*1.e-3
                        derivative,obs = study.rhs(state,packed)
                        expected,energy,losses,pull,wall = independent(state,p,cable,self.law)
                        np.testing.assert_allclose(derivative,expected,atol=1e-8,rtol=1e-9)
                        self.assertAlmostEqual(obs[0]-initial[0],energy-potential,delta=1e-9)
                        self.assertAlmostEqual(obs[1],sum(losses),delta=1e-9)
                        self.assertAlmostEqual(obs[2],pull,delta=1e-7)
                        self.assertAlmostEqual(obs[3],wall,delta=1e-7)
                        np.testing.assert_allclose(obs[8:12],losses,atol=1e-9,rtol=0)
                        self.assertTrue(np.all(np.array(losses)>=0))
                        # At fixed payout there is no external power input.
                        h = 1e-6
                        e1 = study.rhs(state+h*derivative,packed)[1][0]
                        e0 = study.rhs(state-h*derivative,packed)[1][0]
                        self.assertAlmostEqual((e1-e0)/(2*h),-obs[1],delta=2e-6)


class DecayArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.holds = {(row['kg'],row['dt']):row
                     for row in study.read('project/nine-flex-hold.json')['rows']}
        cls.inputs = study.read('project/entry-inputs.json')['endpoints']
        cls.law = flex.joint_law()

    def test_disturbance_and_final_energy(self):
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('physicalFit','stability','fullReturn'):
            self.assertIsNone(self.data[key])
        self.assertEqual(self.data['lossOrder'],['lines','wall','joint','drag'])
        self.assertEqual(self.data['durationS'],12)
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],
                              product((60,120),(.00025,.0005)))
        for r in self.rows:
            hold = self.holds[r['kg'],r['dt']]
            self.assertEqual(r['shape'],hold['shape'])
            cable = self.inputs[str(r['kg'])]['cable']
            for base,c in zip(hold['cases'],r['cases'],strict=True):
                self.assertEqual(base['momentKgMm'],c['momentKgMm'])
                speed = .01 if c['momentKgMm']>=0 else -.01
                self.assertAlmostEqual(c['initialSpeedMps'],speed)
                self.assertLess(c['restAcceleration'],1e-7)
                state,p = study.setup(hold,base)
                self.assertEqual(r['lineC'],p['lineC'])
                start = independent(state,p,cable,self.law)[1]
                energy = .5*(p['mL']+p['mU'])*speed**2
                self.assertAlmostEqual(c['disturbanceJ'],energy,places=10)
                final = np.array(c['finalState'])
                for q in (final[3:7],final[7:11]):
                    self.assertAlmostEqual(np.linalg.norm(q),1.,places=11)
                _,end,_,pull,wall = independent(final,p,cable,self.law)
                self.assertAlmostEqual(c['remainingJ'],end-start,delta=1e-9)
                self.assertAlmostEqual(c['trace'][-1][4],pull,delta=1e-7)
                self.assertAlmostEqual(c['trace'][-1][5],wall,delta=1e-7)
                eye = final[:3]+body.rotate(final[3:7],p['eyes'].mean(axis=0))
                self.assertAlmostEqual(c['trace'][-1][1],1000*(eye[0]-base['q'][0]),delta=1e-8)
                self.assertEqual(len(c['lossJ']),4)
                self.assertGreaterEqual(min(c['lossJ']),0)
                self.assertEqual(c['lossJ'][-1],0.)
                self.assertLessEqual(abs(end-start+sum(c['lossJ'])-energy),
                                     c['maxBalanceErrorJ']+1e-9)

    def test_trace_and_contact_regime(self):
        for r in self.rows:
            for c in r['cases']:
                trace = np.asarray(c['trace'])
                time,shift,energy,dissipated,pull,wall = trace.T
                regular = time[:-1] if c['stop'] else time
                np.testing.assert_allclose(regular,np.arange(len(regular))*.05,rtol=0,atol=1e-10)
                self.assertAlmostEqual(time[-1],c['endS'])
                self.assertAlmostEqual(shift[0],0.)
                self.assertAlmostEqual(energy[0],c['disturbanceJ'])
                self.assertAlmostEqual(dissipated[0],0.)
                self.assertAlmostEqual(energy[-1],c['remainingJ'])
                self.assertAlmostEqual(dissipated[-1],sum(c['lossJ']))
                self.assertTrue(np.all(np.diff(dissipated)>=-1e-12))
                err = c['maxBalanceErrorJ']
                self.assertLessEqual(max(abs(energy+dissipated-energy[0])),err+1e-10)
                self.assertLessEqual(max(np.diff(energy)),2*err+1e-10)
                self.assertLessEqual(c['minPullN'],min(pull)+1e-9)
                self.assertLessEqual(c['minWallN'],min(wall)+1e-9)
                margins = [c[k] for k in ('minPullN','minWallN','wallSpareN',
                                          'jointMarginRad','usageSpare')]
                if c['stop']:
                    self.assertLess(c['endS'],12.)
                    self.assertLessEqual(min(margins),0)
                    continue
                self.assertEqual(c['endS'],12.)
                self.assertGreater(min(margins),0.)
                for i,peak,t in zip(range(4),c['peakMm'],c['peakTimesS'],strict=True):
                    self.assertTrue(3*i<=t<=3*(i+1))
                    self.assertAlmostEqual(t/r['dt'],round(t/r['dt']))
                    values = shift[i*60:(i+1)*60 if i<3 else None]
                    self.assertLessEqual(max(abs(values)),peak+1e-9)

    def test_reflection(self):
        # Reflected positions and velocities are polar. Angular velocities
        # and the vector parts of the quaternions are axial.
        polar,axial = [-1,1,1],[1,-1,-1]
        parity = np.r_[polar,1,axial,1,axial,polar,axial,axial]
        for r in self.rows:
            _,a,b = r['cases']
            self.assertEqual(a['stop'],b['stop'])
            np.testing.assert_allclose(np.asarray(a['finalState'])*parity,b['finalState'],
                                       rtol=0,atol=1e-8)
            np.testing.assert_allclose(np.asarray(a['trace'])*[1,-1,1,1,1,1],b['trace'],
                                       rtol=1e-8,atol=1e-8)
            for k in ('lossJ','peakMm','peakTimesS'):
                np.testing.assert_allclose(a[k],b[k],rtol=1e-8,atol=1e-8)

    def test_step_pairs_and_decay(self):
        pairs = {(r['kg'],r['dt']):r['cases'] for r in self.rows}
        for kg in (60,120):
            for a,b in zip(pairs[kg,.00025],pairs[kg,.0005],strict=True):
                for c in (a,b):
                    self.assertIsNone(c['stop'])
                    self.assertLess(c['maxBalanceErrorJ'],1e-9)
                    self.assertTrue(np.all(np.diff(c['peakMm'])<0))
                    fraction = c['remainingJ']/c['disturbanceJ']
                    self.assertAlmostEqual(fraction,.611 if kg==60 else .270,delta=.0005)
                np.testing.assert_allclose(a['peakMm'],b['peakMm'],atol=1e-6,rtol=0)
                self.assertAlmostEqual(a['remainingJ'],b['remainingJ'],delta=1e-9)


if __name__=='__main__':
    unittest.main()
