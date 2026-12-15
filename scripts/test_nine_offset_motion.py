"""Offline controls for the frozen 22 s mass transfer and paired returns."""
from copy import deepcopy
from dataclasses import dataclass
from math import cos, fsum, pi, sin, sqrt
import unittest
from unittest.mock import patch

import numpy as np

from scripts import nine_offset_motion as study


def rotate(v,a):
    y,z = v[-2:]
    return np.array([y*cos(a)-z*sin(a),y*sin(a)+z*cos(a)])


@dataclass(frozen=True)
class Body:
    kg: float
    gearKg: float
    upperMass: float
    flat: float
    lower: tuple
    eye: tuple
    tips: tuple


class Transform(unittest.TestCase):
    def test_world_local_round_trip(self):
        for shift in ([0.,0.],[120.,0.],[0.,-845.],[.05,-.6]):
            for angle in (0.,pi/2,-pi/2,.068):
                d = study.local(dict(shiftMm=shift),angle)
                self.assertEqual(d[0],0.)
                np.testing.assert_allclose(1000*rotate(d,angle),shift,rtol=0,atol=1e-10)

    def test_shift_moves_reference_without_moving_geometry(self):
        # Supply the archived masses with synthetic eye and tip coordinates.
        # This exercises the adapter without running a solver or reading raw traces.
        for dt in (.00025,.0005):
            p,ref = study.example(dt)
            b = ref['body']
            m = Body(120,ref['gearKg'],b['upperKg'],.068,tuple(b['lowerCentre'][1:]),
                     (.55,.04),((.12,.43),(.72,.41)))
            tips = ((-.08,.12,.43),(.08,.72,.41))
            geometry = {k+'_eye_lower_local_m':[x,*m.eye]
                        for k,x in (('left',-.09),('right',.09))}
            radii = [sqrt(i/b['lowerKg']) for i in b['lowerInertia']]
            cfg = dict(geometry=geometry,body=dict(lower_radius_gyration_m=radii))
            with patch.object(study,'ORIGINAL',return_value=(deepcopy(cfg),m,tips)):
                result,n,changed = study.shifted('revised',dt)
            body = result['body']
            self.assertEqual(body['lower_com_to_joint_local_m'],[0.,*n.lower])
            self.assertAlmostEqual(body['lower_radius_gyration_m'][0]**2*b['lowerKg'],
                                   p['finalPitchKgM2'],places=10)
            self.assertEqual(body['lower_radius_gyration_m'][1:],radii[1:])
            old = [m.lower,m.eye,*m.tips,*tips,*geometry.values()]
            new = [n.lower,n.eye,*n.tips,*changed,*result['geometry'].values()]
            for a,z in zip(old,new,strict=True):
                moved = np.subtract(a,z)
                if len(a)==3:
                    self.assertEqual(moved[0],0.)
                np.testing.assert_allclose(1000*rotate(moved,m.flat),p['shiftMm'],
                                           rtol=0,atol=1e-10)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.old = study.read('project/nine-stock-motion.json')
        cls.control = {r['dt']:r for r in cls.old['rows']}
        cls.frozen = {r['stepMs']/1000:r for r in study.read('project/nine-offset-shift.json')['rows']
                      if r['sample']=='at22'}
        cls.model, = [x['model'] for x in study.read('project/posture-path.json')['cases']
                      if (x['profile'],x['kg'])==('tall',120)]

    def test_grid_sources_and_frozen_distribution(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['control'],self.old['rows'])
        self.assertIs(self.data['placementRejected'],True)
        self.assertCountEqual(self.data['harnessCrossings'],
                              [dict(clip='01_02',frame=i,side='L',target='L thigh band')
                               for i in (1292,1312,1313,1314,1315,1318,1319)])
        for field in ('rangeValidated','physicalFit','peakConverged'):
            self.assertIsNone(self.data[field])
        self.assertCountEqual([r['dt'] for r in self.rows],(.00025,.0005))
        hashes = set()
        for row in self.rows:
            dt = row['dt']
            p,orig = self.frozen[dt],self.control[dt]
            self.assertEqual(row['frozen'],p)
            self.assertEqual(study.example(dt),(p,orig))
            self.assertAlmostEqual(p['activeKg'],2*.082*orig['reading']['paidMm']/1000,places=11)
            self.assertAlmostEqual(p['activeKg']+p['storedKg'],.82)
            for rec in (orig,row):
                self.assertRegex(rec['rawHash'],r'^[0-9a-f]{64}$')
                hashes.add(rec['rawHash'])
            self.assertRegex(row['floorHash'],r'^[0-9a-f]{64}$')
        self.assertEqual(len(hashes),4)

    def test_static_stance_and_retained_masses(self):
        for r in self.rows:
            original = self.control[r['dt']]
            for k in ('kg','case','order','stepMm','planeMm','gearKg'):
                self.assertEqual(r[k],original[k])
                self.assertEqual(r[k],r['static'][k])
            for k in ('matchM','referenceM'):
                self.assertEqual(r[k],r['static'][k])
            p,old,new = r['frozen'],original['body'],r['body']
            for k in ('movingKg','totalKg','lowerKg','upperKg','ratio','capacityAh',
                      'upperCentre','upperInertia'):
                np.testing.assert_allclose(new[k],old[k],rtol=0,atol=1e-10)
            self.assertAlmostEqual(new['totalKg'],120+r['gearKg'])
            self.assertAlmostEqual(new['lowerInertia'][0],p['finalPitchKgM2'],places=10)
            np.testing.assert_allclose(new['lowerInertia'][1:],old['lowerInertia'][1:],
                                       rtol=0,atol=1e-10)
            delta = np.subtract(old['lowerCentre'],new['lowerCentre'])
            self.assertEqual(delta[0],0.)
            world = rotate(delta,self.model['flat'])
            np.testing.assert_allclose(1000*world,p['shiftMm'],rtol=0,atol=1e-9)
            offset = 1000*world[1]*new['lowerKg']/new['totalKg']
            self.assertAlmostEqual(r['static']['heelMm']-self.old['static']['heelMm'],offset,
                                   places=8)

    def test_recorded_inventory_and_reading(self):
        for r in self.rows:
            self.assertEqual(r['availableEachM'],5.)
            lo,hi = r['paidRangeM']
            self.assertTrue(0<lo<=hi<=5.)
            start = r['static']['start']
            self.assertTrue(lo-1e-10<=start['paidMm']/1000<=hi+1e-10)
            self.assertAlmostEqual(start['loadN'],r['events'][0]['loadN'],delta=1e-6)
            s = r['summary']
            if s['endS']<22:
                self.assertTrue(s['stop'])
                continue
            reading = r['reading']
            self.assertTrue(lo-1e-10<=reading['paidMm']/1000<=hi+1e-10)
            self.assertAlmostEqual(s['footN'],reading['loadN'])
            if s['stage']=='reading':
                self.assertTrue(s['stop'])
                self.assertEqual(s['endS'],22)
                self.assertIsNone(r['pause'])
            elif s['stage']=='complete':
                selected, = [t for t in reading['targets'] if not t['reasons']]
                self.assertGreater(sum(selected['pose']['rows']),0.)
                self.assertAlmostEqual(selected['paidMm'],reading['estimateMm'])

    def test_landing_or_preserved_stop(self):
        for r in self.rows:
            s,dt = r['summary'],r['dt']
            if s['stop']:
                self.assertNotEqual(s['stage'],'complete')
                self.assertIsNone(r['landing'])
                continue
            self.assertEqual((s['endS'],s['stage']),(24,'complete'))
            self.assertEqual(r['pause']['count'],round(1/dt)+1)
            self.assertGreater(r['pause']['minWallN'],0)
            landing = r['landing']
            for k in ('rawHash','floorHash','dt','summary','pause'):
                self.assertEqual(landing[k],r[k])
            self.assertEqual(landing['gaps'],s['gaps'])
            a = landing['firstTick']
            loads = landing['floorN']
            self.assertEqual(a,s['landing']['first']['tick'])
            self.assertEqual(len(loads),round(.5/dt))
            self.assertAlmostEqual(loads.count(0)*dt*1000,s['freeMs'])
            gaps = {i for lo,hi in s['gaps'] for i in range(lo,hi)}
            self.assertEqual(gaps,{a+i for i,v in enumerate(loads) if v==0})
            for w,ms in zip(landing['windows'],(10,25,50,100,150,200,250,500),strict=True):
                n = round(ms/1000/dt)
                self.assertEqual((w['startTick'],w['endTick']),(a,a+n))
                self.assertAlmostEqual(w['impulseNs'],fsum(loads[:n])*dt,places=9)
                self.assertAlmostEqual(w['rearNs']+w['frontNs'],w['impulseNs'],places=9)
                self.assertEqual(w['peakN'],max(loads[:n]))
                self.assertAlmostEqual(w['freeMs'],loads[:n].count(0)*dt*1000)
                if ms==50:
                    self.assertAlmostEqual(w['impulseNs'],s['landing']['impulseNs'],places=9)
                    self.assertEqual(w['peakN'],s['landing']['peakN'])


if __name__=='__main__':
    unittest.main()
