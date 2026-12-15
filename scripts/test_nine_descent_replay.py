"""Offline checks of the prescribed descent, independent of the trajectory loop."""
from hashlib import sha256
from itertools import product
import unittest
from unittest.mock import patch

import numpy as np

from scripts import nine_descent_replay as study, test_nine_hold_decay as verify
from simulation.src.odm_sim import stage08a_multibody_3d as native
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port


def indexed(path):
    return {(r['kg'],r['dt']):r for r in study.read('project/nine-'+path+'.json')['rows']}


def to_planar(y,p,origin,derivative):
    lower = np.array(native.rotate(y[3:7],p.rL))
    wl = y[14:17]
    position = origin+y[:3]+lower
    velocity = y[11:14]+np.cross(wl,lower)
    acceleration = (derivative[11:14]+np.cross(derivative[14:17],lower)
                    +np.cross(wl,np.cross(wl,lower)))
    angles = [2*np.arctan2(y[i+1],y[i]) for i in (3,7)]
    return (np.r_[position[1:],angles],np.r_[velocity[1:],wl[0],y[17]],
            np.r_[acceleration[1:],derivative[14],derivative[17]])


class PrescribedLength(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.holds = indexed('flex-hold')
        cls.states = indexed('hold-state')
        cls.motion = indexed('region-motion')
        cls.inputs = study.read('project/entry-inputs.json')['endpoints']
        cls.law = verify.flex.joint_law()

    def test_top_projection_and_loads(self):
        for key,row in self.holds.items():
            top = self.states[key]['samples']['top']
            y,p,origin,sole,props = study.setup(row)
            np.testing.assert_allclose(origin,row['frozen']['originM'],rtol=0,atol=1e-12)
            derivative,obs = study.variable(y,p,props,top['paidM'],top['speed'])
            q,v,a = to_planar(y,p,origin,derivative)
            np.testing.assert_allclose(q,top['q'],atol=1e-12,rtol=0)
            np.testing.assert_allclose(v,top['v'],atol=1e-12,rtol=0)
            np.testing.assert_allclose(a,top['acceleration'],atol=1e-8,rtol=0)
            np.testing.assert_allclose(derivative[[11,15,16,18,19]],0,atol=1e-10,rtol=0)
            self.assertAlmostEqual(obs[2],top['pullN'],delta=1e-7)
            self.assertAlmostEqual(2*obs[3],top['weakN'],delta=1e-7)
            self.assertEqual(top['floorN'],0)
            self.assertTrue(np.all(obs[2:7]>0))
            dt = row['dt']
            nxt = study.matched(y,p,derivative,dt)
            q1,v1,_ = to_planar(nxt,p,origin,derivative)
            v_planar = np.array(top['v'])+dt*np.array(top['acceleration'])
            np.testing.assert_allclose(v1,v_planar,atol=1e-11,rtol=0)
            np.testing.assert_allclose(q1,q+dt*v_planar,atol=1e-13,rtol=0)

    def test_moving_length_forces(self):
        for key,row in self.holds.items():
            cable = self.inputs[str(row['kg'])]['cable']
            y,p,_,_,props = study.setup(row)
            np.testing.assert_equal(props,[cable[k] for k in (
                'ea_n','termination_stiffness_n_per_m','damping_n_s_per_m',
                'termination_damping_n_s_per_m')])
            # Offset the body laterally as well as vertically so both lines
            # remain taut but have different forces and radial velocities.
            y[:2] += [.0001,-.1]
            y[11:] = [.005,-.04,.002,.013,-.009,.003,-.011,.001,.015]
            paid = p.paidM+.098
            for speed in (-.03,.03):
                def moving(length,chord,radial,unused,*args):
                    return cable_energy_port(length,chord,radial,speed,*args)
                params = dict(p._asdict(),paidM=paid)
                with patch.object(verify,'cable_energy_port',moving):
                    expected,energy,losses,pull,wall = verify.independent(y,params,cable,self.law)
                derivative,obs = study.variable(y,p,props,paid,speed)
                self.assertGreater(pull,0)
                self.assertAlmostEqual(obs[0],energy,delta=1e-9)
                self.assertAlmostEqual(obs[1],sum(losses),delta=1e-9)
                np.testing.assert_allclose(obs[8:12],losses,rtol=0,atol=1e-9)
                self.assertAlmostEqual(obs[2],pull,delta=1e-7)
                self.assertAlmostEqual(obs[3],wall,delta=1e-7)
                np.testing.assert_allclose(derivative,expected,atol=1e-8,rtol=1e-10)

    def test_admission_guards(self):
        row = self.holds[60,.0005]
        y,p,origin,sole,props = study.setup(row)
        # At the normal hold, excessive payout rate invalidates the
        # shifted extension even when the geometric line remains taut.
        for paid,rate in ((p.paidM,10.),(p.paidM+.01,-20.)):
            _,obs = study.variable(y,p,props,paid,rate)
            self.assertEqual(obs[2],0.)
        y[1] -= 1.
        self.assertLess(study.clearance(y,origin,sole),0.)

    def test_first_floor_kinematics(self):
        for key,row in self.holds.items():
            _,p,_,sole,_ = study.setup(row)
            trial = self.motion[key]['trial']
            s = self.states[key]['samples']['contact']
            hit = trial['summary']['landing']['first']
            self.assertEqual(hit['tick'],s['tick'])
            self.assertEqual(sole.shape,(2,3))
            a = s['q'][2]
            arms = sole-p.rL
            height = s['q'][0]+arms[:,1]*np.cos(a)-arms[:,2]*np.sin(a)
            speed = s['v'][0]-s['v'][2]*(arms[:,1]*np.sin(a)+arms[:,2]*np.cos(a))
            i = np.argmin(height)
            self.assertAlmostEqual(1000*height[i],hit['gapMm'],delta=1e-8)
            self.assertAlmostEqual(speed[i],hit['verticalMps'],delta=1e-10)


class DescentArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.inputs = indexed('descent-input')
        cls.states = indexed('hold-state')
        cls.motion = indexed('region-motion')
        cls.posture = {(r['kg'],r['profile']):r['model']
                       for r in study.read('project/posture-path.json')['cases']}

    def test_prescribed_sources(self):
        pins = self.data['sources']
        self.assertIn('project/nine-descent-input.json',pins)
        for path,digest in pins.items():
            self.assertEqual(sha256((study.ROOT/path).read_bytes()).hexdigest(),digest,path)
        self.assertEqual(study.COLUMNS,study.read(study.SOURCE)['columns'])
        self.assertEqual(self.data['columns'],study.COLUMNS[2:])
        for field in ('landing','physicalFit','stability'):
            self.assertIsNone(self.data[field])
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.data['rows']],
                              product((60,120),(.00025,.0005)))
        for r in self.data['rows']:
            key = r['kg'],r['dt']
            source = self.inputs[key]
            for name in ('rawHash','floorHash','sampleHash','shape','contactTick'):
                self.assertEqual(r[name],source[name])
            self.assertEqual(r['contactTick'],self.states[key]['samples']['contact']['tick'])
            top = self.states[key]['samples']['top']
            expected = [*top['q'],*top['v'],top['wallN'],top['weakN'],top['pullN'],0]
            for branch in ('matched','rk4'):
                first = r[branch]['trace'][0]
                self.assertEqual(first['tick'],top['tick'])
                self.assertEqual(first['original'][:12],expected)
                self.assertEqual(first['original'][-1],top['comY'])
                np.testing.assert_allclose(first['model'],first['original'],atol=1e-7,rtol=0)

    def test_trace_geometry(self):
        for r in self.data['rows']:
            b = self.motion[r['kg'],r['dt']]['trial']['body']
            model = self.posture[r['kg'],r['shape']]
            _,ly,lz = b['lowerCentre']
            _,uy,uz = b['upperCentre']
            for branch in ('matched','rk4'):
                for side in ('model','original'):
                    x = np.asarray([v[side] for v in r[branch]['trace']])
                    self.assertEqual(x.shape[1],14)
                    self.assertTrue(np.isfinite(x).all())
                    h,_,a,t = x[:,:4].T
                    joint = h+ly*np.cos(a)-lz*np.sin(a)
                    high = joint+uy*np.cos(t)-uz*np.sin(t)
                    com = (b['lowerKg']*h+b['upperKg']*high)/b['totalKg']
                    gaps = [joint+y*np.cos(a-model['flat'])-z*np.sin(a-model['flat'])
                            for y,z in model['sole']]
                    np.testing.assert_allclose(x[:,13],com,atol=1e-11,rtol=0)
                    np.testing.assert_allclose(x[:,12],np.min(gaps,axis=0),atol=1e-8,rtol=0)
                    self.assertTrue(np.all(x[:,11]==0))
                    self.assertTrue(np.all(x[:,12]>0))
                    self.assertTrue(np.all(x[:,8]>=2*x[:,9]-1e-7))
                    self.assertTrue(np.all(x[:,9:11]>0))

    def test_coverage_peaks_and_stops(self):
        columns = self.data['columns']
        for r in self.data['rows']:
            start = round(12/r['dt'])
            for branch in ('matched','rk4'):
                run = r[branch]
                ticks = [s['tick'] for s in run['trace']]
                self.assertEqual(ticks,sorted(set(ticks)))
                self.assertEqual(ticks[-1],run['endTick'])
                self.assertLess(ticks[-1],r['contactTick'])
                self.assertEqual(set(run['peakTicks']),set(columns))
                self.assertEqual(set(run['peakErrors']),set(columns))
                regular = set(range(start,run['endTick']+1,round(.25/r['dt'])))
                self.assertEqual(set(ticks),regular.union(run['peakTicks'].values(),[run['endTick']]))
                model = np.array([s['model'] for s in run['trace']])
                reference = np.array([s['original'] for s in run['trace']])
                errors = abs(model-reference)
                for name,series in zip(columns,errors.T,strict=True):
                    self.assertEqual(run['peakErrors'][name],max(series))
                    self.assertEqual(run['peakTicks'][name],ticks[np.argmax(series)])
                self.assertEqual(len(run['lateral']),4)
                np.testing.assert_allclose(run['lateral'],0,rtol=0,atol=1e-10)
                self.assertTrue(0<run['minGapM']<=min(model[:,12]))
                self.assertLessEqual(run['minPullN'],min(model[:,10])+1e-9)
                self.assertLessEqual(2*run['minWallN'],min(model[:,9])+1e-9)
                margin = min(run[k] for k in ('minPullN','minWallN','wallSpareN',
                                               'jointMarginRad','usageSpare'))
                if run['stop']=='Changed load regime':
                    self.assertLessEqual(margin,0.)
                else:
                    self.assertGreater(margin,0.)
                if run['stop'] is None:
                    self.assertEqual(run['endTick'],r['contactTick']-1)
                else:
                    self.assertIn(run['stop'],('Changed load regime','Sole reached floor'))
                    self.assertLess(run['endTick'],r['contactTick']-1)

    def test_integrator_comparison(self):
        # Regression bounds on the supplied centred traces, in each
        # column's native units. No contact impulse is part of this test.
        for r in self.data['rows']:
            matched,rk4 = r['matched'],r['rk4']
            for run in (matched,rk4):
                self.assertIsNone(run['stop'])
                self.assertEqual(run['peakErrors']['floorN'],0.)
            loads = ('pullN','weakN','wallN')
            for name in self.data['columns']:
                self.assertLess(matched['peakErrors'][name],1e-6 if name in loads else 1e-9)
            self.assertLess(rk4['peakErrors']['gapM'],1e-6)
            for name in loads:
                self.assertLess(rk4['peakErrors'][name],.05)


if __name__=='__main__':
    unittest.main()
