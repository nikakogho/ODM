"""Offline checks for time order, contact, matching and virtual moment sensitivity."""
from hashlib import sha256
from itertools import product
import json
import math
import unittest

import numpy as np

from scripts import pulse_response as pulse, pulse_geometry as geometry


def read(path):
    return json.loads((pulse.ROOT/path).read_bytes())


D = read(pulse.OUTPUT)
G = read(geometry.OUTPUT)
M = pulse.pc.PLAN['modes']
GRID = set(product(M, (60,120), (-1,1), (.0005,.00025)))


def key(r):
    return (r['mode'], r['kg'], r['sign'], r['dt'])


class Pulse(unittest.TestCase):
    def test_pulse_and_exposure(self):
        self.assertEqual([pulse.pc.pulse(t) for t in (0,1.5,2,2.5,5)], [0,0,1,0,0])
        for dt in (.0005,.00025):
            self.assertAlmostEqual(math.fsum(pulse.pc.pulse(i*dt)*dt for i in range(round(3/dt))), .5)
        self.assertEqual(D['plan'], pulse.pc.PLAN)
        for data in (D, G):
            self.assertEqual(len(data['rows']), 16)
            self.assertEqual({key(r) for r in data['rows']}, GRID)
            for path, digest in data['sources'].items():
                self.assertEqual(sha256((pulse.ROOT/path).read_bytes()).hexdigest(), digest, path)
        for r in D['rows']:
            self.assertAlmostEqual(r['peakNm'], r['kg']*9.80665*.025)
            self.assertAlmostEqual(r['impulseNms'], .5*r['sign']*r['peakNm'])

    def test_control_and_event(self):
        trips = {'shared': {60:3.965,120:3.375}, 'separate': {60:2.785,120:2.625}}
        archives = dict(shared=read(pulse.pc.prior.OUTPUT), separate=read(pulse.pc.cases.probe.BASE))
        for r in D['rows']:
            mode, kg, sign, dt = key(r)
            quiet, = [p for p in archives[mode]['rows'] if (p['kg'],p['sign'],p['dt']) == (kg,0,dt)]
            self.assertEqual(quiet['prefix'], r['prefix'])
            self.assertEqual(r['prefix']['count'], 76)
            self.assertEqual(r['maxSentGapA']==0, mode=='shared')
            self.assertGreater(r['endRad'], .2)
            self.assertLessEqual(r['priorRad'], .2)
            self.assertGreater(r['minChangeRad'], 0)
            self.assertGreater(r['minRate'], 0)
            self.assertEqual(r['endS'], r['tripS'])
            self.assertAlmostEqual(r['tripS'], trips[mode][kg])
            self.assertEqual(r['fault'], 'BODY_TILT_LIMIT')
            self.assertFalse(r['completed'])
            self.assertEqual(r['losses'], 0)
            self.assertGreater(r['minimumShare'], .36)
            self.assertLess(r['maxUtilization'], 1)
            self.assertTrue(r['energyPass'])
            for k, limit in pulse.LIMITS.items():
                self.assertLess(r['energyJ'][k], limit)
            a = r['afterRelease']
            self.assertGreater(a['minimumNm'], 0)
            self.assertAlmostEqual(a['netNms'], a['equalNms']+a['gapNms'])
            self.assertLess(a['throughS'], r['tripS'])

    def test_time_steps_and_plots(self):
        self.assertEqual(len(D['pairs']), 8)
        for p in D['pairs']:
            self.assertTrue(p['sameTrip'])
            self.assertLess(p['lineDifferenceN'], .226)
            self.assertLess(p['tiltDifferenceRad'], .000084)
        self.assertEqual(len(D['plots']),4)
        rows = {key(r):r for r in D['rows']}
        for p in D['plots']:
            ref = rows[p['mode'],p['kg'],1,.00025]
            points = dict(p['values'])
            self.assertAlmostEqual(max(points), ref['tripS'])
            self.assertAlmostEqual(points[2.5], ref['releaseRad'])
            self.assertAlmostEqual(points[max(points)], ref['endRad'])

    def test_recomputed_frozen_line_direction(self):
        p = np.array([[[-1.,0,0],[1.,0,0]], [[-1.,0,0],[1.,0,0]]])
        fixed = p+[0,3,0]
        travel = np.array([[[0,1,0],[0,1,0]],[[-1,0,0],[-1,0,0]]])
        data = (p, fixed, travel, np.zeros((2,3)), np.ones((2,2)), None)
        f0, m0, z = geometry.evaluate(data, 1, 100)
        np.testing.assert_allclose(f0, [[0,1,0],[0,1,0]])
        np.testing.assert_allclose(m0, 0)
        self.assertAlmostEqual(z[0], -.6/math.sqrt(9.01))

    def test_sensitivity(self):
        rows = {key(r): r for r in D['rows']}
        for r in G['rows']:
            self.assertEqual(r['n'], rows[key(r)]['afterRelease']['n'])
            h = {v['riseMm']:v for v in r['heights']}
            self.assertEqual(h[0]['opposingCount'], 0)
            self.assertEqual(h[50]['opposingCount']==r['n'], r['mode']=='shared')
            self.assertEqual(h[100]['opposingCount'], r['n'])
            self.assertLess(h[100]['maxNm'], 0)
