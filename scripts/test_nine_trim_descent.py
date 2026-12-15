"""Offline reconstruction of trimmed pre-contact, equal-payout motion."""
from hashlib import sha256
from itertools import product
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

from scripts import nine_trim_descent_input as inputs
from scripts import nine_spatial_sole as foot
from scripts import test_nine_hold_decay as verify
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port


def key(r):
    return r['kg'],r['dt'],r['cellsPerSide']


def rotation(q):
    return Rotation.from_quat(np.roll(q,-1)).as_matrix()


def controls(cells):
    return [('centred',False),('nominal',False),('reflected',False)]+(
        [('nominal',True)] if cells==725 else [])


def signals(state,p,origin,rings,cable,law,paid,speed,dt,radius):
    y = np.asarray(state)
    L = rotation(y[3:7])
    pull = []

    def moving(length,chord,radial,unused,*args):
        port = cable_energy_port(length,chord,radial,speed,*args)
        pull.append(port['tension_n'])
        return port

    with patch.object(verify,'cable_energy_port',moving):
        params = dict(p._asdict(),paidM=paid)
        dy = verify.independent(y,params,cable,law)[0]
    w = y[14:17]
    # Group the tips by their local side, independent of storage order.
    arm = p.tips@L.T
    depth = y[2]+arm[:,2]-p.wallZ
    speed_z = y[13]+np.cross(w,arm)[:,2]
    loads = np.where(depth>0,np.minimum(p.wallK*depth+p.wallC*np.maximum(0.,speed_z),p.wallCap),0.)
    sides = [sum(loads[p.tips[:,0]*sign>0]) for sign in (-1,1)]
    eye = y[:3]+L@p.eyes.mean(axis=0)
    # Ring height is affine in sine and cosine. Its lower support is
    # the centre projection minus the norm of the two coefficients.
    projected = rings.reshape(2,6,3,3)@L[1]
    height = projected[:,:,0]-np.linalg.norm(projected[:,:,1:],axis=2)
    gaps = 1000*(np.min(height,axis=1)+y[1]+origin[1])
    centre = L@p.rL
    vl = y[11:14]+np.cross(w,centre)
    al = dy[11:14]+np.cross(dy[14:17],centre)+np.cross(w,np.cross(w,centre))
    bound = max(0,-(vl+dt*al)[1])+radius*np.linalg.norm(w+dt*dy[14:17])
    return np.r_[gaps,sides,pull,eye[0]*1000,1000*dt*bound]


class TrimDescent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def rows(name):
            return foot.read('project/nine-'+name+'.json')['rows']
        cls.holds = {key(r):r for r in rows('trim-hold-3d')}
        cls.tensors = {(*key(r),r['case']):r for r in rows('upper-tensor')}
        cls.state = {(r['kg'],r['dt']):r['samples'] for r in rows('hold-state')}
        cls.reference = {(r['kg'],r['dt']):r for r in rows('descent-replay')}
        cls.archive = foot.read('project/nine-trim-descent.json')
        cls.cable = foot.read('project/entry-inputs.json')['endpoints']
        cls.law = verify.flex.joint_law()
        cls.models = {}
        for index,row in cls.holds.items():
            for name,zero in controls(index[-1]):
                case, = [c for c in row['cases'] if c['case']==name]
                cls.models[index,name,zero] = inputs.setup(row,case,zero_yz=zero)

    def test_initial_offsets(self):
        for index,row in self.holds.items():
            f = row['frozen']
            top = self.state[index[:2]]['top']
            reference = self.holds[(*index[:2],881)]['cases'][0]
            self.assertEqual(reference['case'],'centred')
            for name,zero in controls(index[-1]):
                case, = [c for c in row['cases'] if c['case']==name]
                y,p,origin,rings,props = self.models[index,name,zero]
                tensor = self.tensors[index+(name,)]
                for attr,field in [('IL','lowerKgM2'),('rL','lowerLocalM'),('rU','upperLocalM'),
                                   ('IU','upperZeroYzKgM2' if zero else 'upperKgM2')]:
                    np.testing.assert_allclose(getattr(p,attr),tensor[field],rtol=0,atol=1e-12)
                self.assertAlmostEqual(p.mL,tensor['lowerKg'])
                self.assertAlmostEqual(p.mU,tensor['upperKg'])
                self.assertAlmostEqual(p.mU*1000*p.rU[0],case['momentKgMm'])
                self.assertAlmostEqual(p.paidM,top['paidM'])
                np.testing.assert_allclose(origin,f['originM'],atol=1e-12,rtol=0)
                # Compare the rotations in world coordinates. The 12 s
                # reference is a moving pose, not an exact static root.
                delta = np.subtract(case['q'],reference['q'])
                base = Rotation.from_euler('xyz',delta[3:6]).as_matrix()
                lower = base@Rotation.from_euler('x',top['q'][2]).as_matrix()
                relative = delta[6:]+[top['q'][3]-top['q'][2],0.,0.]
                upper = lower@Rotation.from_rotvec(relative).as_matrix()
                np.testing.assert_allclose(rotation(y[3:7]),lower,rtol=0,atol=1e-11)
                np.testing.assert_allclose(rotation(y[7:11]),upper,rtol=0,atol=1e-11)
                np.testing.assert_allclose(y[:3],delta[:3]+base@f['joint'],rtol=0,atol=1e-11)
                np.testing.assert_allclose(y[14:],[top['v'][2],0,0,top['v'][3],0,0],atol=1e-13)
                vl = y[11:14]+np.cross(y[14:17],lower@p.rL)
                np.testing.assert_allclose(vl,[0,*top['v'][:2]],rtol=0,atol=1e-13)
                self.assertEqual(rings.shape,(2,6,9))
                self.assertGreater(min(foot.clearance(y,origin,rings)),.4)

    def test_controls(self):
        self.assertCountEqual([key(r) for r in self.archive['rows']],
                              product((60,120),(.00025,.0005),(725,881)))
        for field in ('physicalFit','stability','landing'):
            self.assertIsNone(self.archive[field])
        for path,digest in self.archive['sources'].items():
            self.assertEqual(sha256((foot.ROOT/path).read_bytes()).hexdigest(),digest,path)
        for r in self.archive['rows']:
            idx = key(r)
            self.assertCountEqual([(c['case'],c['zeroYz']) for c in r['cases']],controls(idx[-1]))
            self.assertEqual(r['shape'],self.holds[idx]['shape'])
            for field in ('contactTick','sampleHash'):
                self.assertEqual(r[field],self.reference[idx[:2]][field])
            group = [v for row in self.archive['rows'] if key(row)[:2]==idx[:2]
                     for v in row['cases']]
            tick = min(v['endTick'] for v in group)
            def common(case):
                sample, = [s for s in case['trace'] if s[0]==tick]
                return np.array(sample[1:])
            control, = [v for row in self.archive['rows'] if key(row)==idx[:2]+(881,)
                        for v in row['cases'] if v['case']=='centred']
            for c in r['cases']:
                m = self.tensors[idx+(c['case'],)]
                self.assertEqual(c['momentKgMm'],m['momentKgMm'])
                self.assertEqual(c['commonTick'],tick)
                np.testing.assert_allclose(c['commonDeltaFrom881Centred'],common(c)-common(control),
                                           atol=1e-12,rtol=0)

    def test_endpoints(self):
        for r in self.archive['rows']:
            idx = key(r)
            top = self.state[idx[:2]]['top']
            cable = self.cable[str(idx[0])]['cable']
            for c in r['cases']:
                state,p,origin,rings,_ = self.models[idx,c['case'],c['zeroYz']]
                np.testing.assert_allclose(c['initialState'],state,rtol=0,atol=1e-13)
                cmd = c['finalCommand']
                for y,rec,paid,speed in [(state,c['trace'][0],top['paidM'],top['speed']),
                                        (c['finalState'],c['trace'][-1],cmd['paidM'],cmd['speedMS'])]:
                    for i in (3,7):
                        self.assertAlmostEqual(np.linalg.norm(y[i:i+4]),1.,places=11)
                    expected = signals(y,p,origin,rings,cable,self.law,paid,speed,idx[1],c['radiusM'])
                    np.testing.assert_allclose(rec[1:],expected,rtol=0,atol=1e-8)

    def test_reflection(self):
        polar,axial = [-1,1,1],[1,-1,-1]
        parity = np.r_[polar,1,axial,1,axial,polar,axial,axial]
        for r in self.archive['rows']:
            cases = {c['case']:c for c in r['cases'] if not c['zeroYz']}
            a,b = cases['nominal'],cases['reflected']
            for name in ('endTick','stop','finalCommand'):
                self.assertEqual(a[name],b[name])
            for name in ('initialState','finalState'):
                np.testing.assert_allclose(parity*a[name],b[name],atol=1e-8,rtol=0)
            left = {v[0]:v[1:] for v in a['trace']}
            right = {v[0]:v[1:] for v in b['trace']}
            common = sorted(left.keys() & right.keys())
            self.assertEqual((common[0],common[-1]),(round(12/r['dt']),a['endTick']))
            reverse = np.array([left[t] for t in common])[:,[1,0,3,2,5,4,6,7]]
            reverse[:,6] *= -1
            np.testing.assert_allclose(reverse,[right[t] for t in common],atol=1e-7,rtol=0)
            self.assertAlmostEqual(a['peakSplitMm'],b['peakSplitMm'],delta=1e-8)

    def test_clearance_guard_and_stops(self):
        for r in self.archive['rows']:
            idx = key(r)
            samples = self.state[idx[:2]]
            for c in r['cases']:
                _,p,_,rings,_ = self.models[idx,c['case'],c['zeroYz']]
                # Independently enclose each elliptical ring by a ball
                # at its centre, using the largest projected semiaxis.
                extent = np.linalg.norm(rings[:,:,:3]-p.rL,axis=2)
                axes = rings[:,:,3:].reshape(2,6,2,3)
                radius = np.max(extent+np.linalg.norm(axes,ord=2,axis=(2,3)))
                self.assertGreaterEqual(c['radiusM']+1e-11,radius)
                trace = np.asarray(c['trace'])
                tick,left,right,wl,wr,pull_l,pull_r,x,bound = trace.T
                self.assertEqual(tick[0],samples['top']['tick'])
                self.assertEqual(tick[-1],c['endTick'])
                self.assertLess(c['endTick'],samples['contact']['tick'])
                self.assertTrue(np.all(np.diff(tick)>0))
                self.assertIn(c['commonTick'],tick)
                self.assertTrue(np.all(bound>=0.))
                self.assertTrue(np.isfinite(trace).all())
                gap = np.minimum(left,right)
                self.assertTrue(np.all(gap>0))
                self.assertTrue(0<c['minGapMm']<=min(gap)+1e-10)
                self.assertTrue(np.all(gap[:-1]>2*bound[:-1]))
                consecutive = np.diff(tick)==1
                for side in (left,right):
                    self.assertTrue(np.all((-np.diff(side)-bound[:-1])[consecutive]<=1e-9))
                split = abs(left-right)
                self.assertAlmostEqual(c['peakSplitMm'],max(split),delta=1e-10)
                self.assertAlmostEqual(c['peakWallSplitN'],max(abs(wr-wl)),delta=1e-10)
                self.assertAlmostEqual(c['peakPullSplitN'],max(abs(pull_r-pull_l)),delta=1e-10)
                self.assertIn(c['peakSplitTick'],tick)
                self.assertAlmostEqual(c['peakSplitMm'],split[tick==c['peakSplitTick']][0])
                self.assertLessEqual(c['minPullN'],min(min(pull_l),min(pull_r))+1e-8)
                self.assertLessEqual(2*c['minWallN'],min(min(wl),min(wr))+1e-8)
                margin = min(c[k] for k in ('minPullN','minWallN','wallSpareN',
                                             'usageSpare','jointMarginRad'))
                self.assertEqual(margin<=0,c['stop']=='load regime')
                if c['stop']=='clearance guard':
                    self.assertLessEqual(gap[-1],2*bound[-1])
                elif c['stop'] is None:
                    self.assertGreater(gap[-1],2*bound[-1])
                    self.assertEqual(c['endTick'],samples['contact']['tick']-1)
                else:
                    self.assertEqual(c['stop'],'load regime')

    def test_original_centred_control(self):
        for r in self.archive['rows']:
            c, = [c for c in r['cases'] if c['case']=='centred']
            trace = np.array(c['trace'])
            np.testing.assert_allclose(trace[:,[1,3,5]],trace[:,[2,4,6]],atol=1e-9,rtol=0)
            np.testing.assert_allclose(trace[:,7],0,atol=1e-9,rtol=0)
            if r['cellsPerSide']!=881:
                continue
            original = self.reference[r['kg'],r['dt']]['matched']
            ref = {v['tick']:v['model'] for v in original['trace']}
            overlap = [v for v in trace if v[0] in ref]
            self.assertGreaterEqual(len(overlap),10)
            for t,gl,gr,wl,wr,pl,pr,_,_ in overlap:
                model = ref[t]
                np.testing.assert_allclose([gl,gr,wl+wr,pl,pr],
                    [model[12]*1000]*2+[model[8]]+[model[10]]*2,atol=1e-7,rtol=0)


if __name__=='__main__':
    unittest.main()
