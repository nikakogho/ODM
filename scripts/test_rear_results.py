"""Verify every point-price certificate, trial layout and independently solved control."""
from itertools import combinations
import unittest
import numpy as np
from scripts import rear_results as results, rear_archive as archive

cases,b = results.cases,results.bound
read = cases.maps.layout.read


class Rear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(results.OUTPUT)
        cls.replay = read(cases.OUTPUT)
        cls.mask = read(archive.OUTPUT)
        cls.grid = archive.decode(cls.mask['rows'])

    def test_sources_and_controls(self):
        self.assertEqual(self.replay['sources'],cases.hashes())
        self.assertEqual(self.data['sources'],results.hashes())
        self.assertEqual(self.mask['masks'],self.replay['masks'])
        self.assertEqual(archive.encode(self.grid),self.mask['rows'])
        self.assertEqual(self.data['floors'],[results.pitch.limits(ymax=y) for y in results.HEIGHTS])
        self.assertEqual(self.data['needed'],results.required(self.data['floors']))
        for h in [-100,50,150,250,320,380]:
            for bound in results.pitch.limits(ymax=h):
                self.assertGreaterEqual(bound['minDepthMm']+b.SLOPE*h,self.data['needed']-1e-6)

    def test_certificate(self):
        self.assertEqual(len(self.data['certificates']),6)
        for r in self.data['certificates']:
            margin,j = r['margin'],r['endpoint']
            cert = b.certify(self.grid,margin,j,r['points'])
            self.assertAlmostEqual(r['upper'],cert['upper'])
            self.assertEqual(r['shortfallMm']>0,margin>0 or j==1)
            # Sum prices by direct membership, without a prefix image or LP.
            for key,lower,score,(x,y,a,c) in b.tables(self.grid,margin,j):
                net = score.copy()
                for i,k,value in r['points']:
                    net[(x<=i)&(i<a)&(y<=k)&(k<c)] -= value
                self.assertAlmostEqual(cert['groups'][key],max(lower,net.max(initial=lower)))

    def test_unassigned_upper_mass(self):
        fixed = [v for v in b.search.reference() if v['key'] not in b.search.KEYS]
        front = max(v['centre'][2]+v['mm'][2]/2 for v in fixed)
        self.assertEqual(front,263.5)
        for r in self.data['certificates']:
            mass = [.74,.54][r['endpoint']]
            self.assertGreater(r['shortfallMm']+(350-front)*mass/24,1.47)
            self.assertGreater(350+24*r['shortfallMm']/mass,311.26)

    def test_layouts(self):
        self.assertEqual(len(self.replay['cases']),6)
        for r in self.replay['cases']:
            self.assertEqual((r['poses']['drawings'],r['motion']['drawings']),(51,23730))
            self.assertEqual(r['perMesh'],[0,0])
            _,example = b.search.greedy(self.grid,r['margin'],r['slope'])
            self.assertEqual(r['items'],example['items'])
            self.assertEqual(r['properties'],example['properties'])
            for i in [0,1,9,10]:
                self.assertEqual(r['items'][i],b.search.reference()[i])
            for u,v in combinations(r['items'],2):
                gap = abs(np.subtract(u['centre'],v['centre']))-np.add(u['mm'],v['mm'])/2
                self.assertGreaterEqual(max(gap),0)
                if max(u['centre'][2],v['centre'][2])<0:
                    self.assertGreaterEqual(max(gap),2*r['margin'])

    def test_statics(self):
        rows = [results.summarize(r) for r in self.replay['cases']]
        self.assertEqual(rows,self.data['rows'])
        solutions = [(i,j,e['witness']) for i,v in enumerate(rows) for j,e in enumerate(v['endpoints'])
                     if e['witness']]
        self.assertEqual(len(solutions),1)
        i,j,trial = solutions[0]
        self.assertEqual((i,j),(1,0))
        self.assertLess(max(trial['residuals'].values()),1e-7)
        self.assertGreater(trial['minimumShare'],.1)
        self.assertLess(trial['minimumShare'],.105)
