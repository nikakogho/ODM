"""Offline checks on the frozen survey aggregates and paired comparison."""
from copy import deepcopy
import json
import unittest

from scripts import fit_flare as flare


class TestFlare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(flare.PROTOCOL.with_name('summary.json').read_bytes())

    def test_aggregate_sources_and_replay(self):
        self.assertEqual(flare.manifest(),self.data['hashes'])
        self.assertEqual(self.data['surveySha256'],flare.PROFILE['surveySha256'])
        self.assertEqual(self.data['k'],flare.PROFILE['budget']['k'])
        self.assertEqual(self.data['gridCells'],54)
        self.assertEqual(self.data['valid'],5428)
        self.assertEqual(self.data['invalid'],{'dimensions':0,'order':0})
        self.assertEqual(self.data['errorCases'],0)
        self.assertEqual(self.data['straight']['contact'],1535)
        self.assertEqual(self.data['straight']['waist'],1314)
        for key,val in flare.BASE['independent'].items():
            self.assertEqual(self.data['straight'][key],val)
        for mode in flare.PLAN['variants']:
            groups = self.data[mode]['byGroup']
            self.assertEqual(groups['Shoulder yoke'],311)
            self.assertEqual(groups['Back panel'],17)
        self.assertTrue(self.data['referenceReproduced'])

    def test_all_pair_marginals(self):
        flare.validate(self.data,5428)
        self.assertEqual([(self.data[m]['contact'],self.data[m]['waist']) for m in flare.PLAN['variants']],
                         [(1535,1314),(669,392),(314,0)])
        self.assertTrue(self.data['preferHipForDrawing'])
        for key,(left,right) in flare.PAIRS.items():
            for scope,field in [('any','contact'),('waist','waist')]:
                pair = self.data['paired'][key][scope]
                self.assertEqual(self.data[left][field]-self.data[right][field],
                                 pair['cleared']-pair['newContact'])
                self.assertEqual(5428-self.data[left][field],pair['neither']+pair['newContact'])
                corrupted = deepcopy(self.data)
                corrupted['paired'][key][scope]['newContact'] += 1
                with self.assertRaises(ValueError):
                    flare.validate(corrupted,5428)

    def test_decision_rule_rejects_reversals_and_incomplete_evidence(self):
        for k,v in flare.decide(self.data).items():
            self.assertEqual(self.data[k],v)
        for key in ['hipVsStraight','hipVsFixed']:
            altered = deepcopy(self.data)
            altered['paired'][key]['any']['newContact'] += 1
            self.assertFalse(flare.decide(altered)['preferHipForDrawing'])
        altered = deepcopy(self.data)
        altered['errorCases'] += 1
        self.assertFalse(flare.decide(altered)['preferHipForDrawing'])

    def test_synthetic_worker(self):
        probe = dict(waistWidth=300,waistDepth=210,hipWidth=390,chestHeight=215,shoulderHeight=370,
                     chestWidth=300,chestDepth=265,shoulderWidth=410,waistCircumference=900,backLength=440)
        result = flare.worker([probe,dict(probe,waistDepth=-1),dict(probe,chestHeight=500)])
        self.assertEqual(result['valid'],1)
        self.assertEqual(result['invalid'],{'dimensions':1,'order':1})
        self.assertEqual(result['straight']['waist'],1)


if __name__=='__main__':
    unittest.main()
