"""Independent arithmetic and scope checks for the robot joint price comparison."""
import json
import unittest
from scripts import joint_cost as study


class JointCost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        cls.spec = json.loads((study.ROOT/'project/joint-inputs.json').read_bytes())

    def test_sources_and_gaps(self):
        self.assertEqual(self.d,study.report())
        self.assertEqual(self.d['pairUsd'],round(2398*1.0754/7.1966,2))
        for key in ('compatible','installedKg','additionalUsd','totalUsd'):
            self.assertIsNone(self.d[key])

    def test_mass(self):
        self.assertLess(150*.3048,self.d['carriedM'])
        self.assertEqual(self.d['longStockM'],60.96)
        self.assertEqual(self.d['carriedM'],50)
        mass = .8+1.2+3.45934+50*.082+4.96+2.11
        self.assertAlmostEqual(mass,self.d['retainedKg'])
        self.assertAlmostEqual(mass+2*1.4+3*.45359237,self.d['partialOverKg'])
        self.assertAlmostEqual(mass+2*1.42+2.5,self.d['allowanceCaseKg'])

    def test_prices(self):
        for k,rope in [('twoShort',419.90),('regular',274.95),('sale',219.96)]:
            row = self.d['rows'][k]
            extra = 319.99+258+358.34+304.99+rope
            self.assertAlmostEqual(row['newUsd'],extra)
            self.assertAlmostEqual(row['withPaidUsd'],extra+416.29)
            room = 2000-416.29-extra
            self.assertAlmostEqual(row['roomUsd'],room)
            self.assertAlmostEqual(row['roomAfterBrakeExampleUsd'],room-727.1)
            self.assertAlmostEqual(row['roomBeforeLimiterAndBrakeUsd'],room+258)
            self.assertLess(room+258,727.1)

    def test_motion_scope(self):
        a = self.spec['actuator']
        self.assertNotEqual(a['otherTestRpm'],a['chineseRatedTestRpm'])
        self.assertEqual(len(self.d['runs']),6)
        self.assertEqual({(r['kg'],r['dt']) for r in self.d['runs']},
                         {(kg,dt) for kg in [60,90,120] for dt in [.0005,.00025]})
        for r in self.d['runs']:
            self.assertEqual(r['seconds'],24)
            self.assertLess(r['rpm'],min(a['curveStartRpm'],a['overloadTestRpm']))
            self.assertAlmostEqual(r['rpm'],36.58,places=2)
            self.assertLess(r['lineNm'],a['stallRatedNm'])
            self.assertAlmostEqual(r['lineNm'],{60:12.71,90:17.34,120:21.93}[r['kg']],places=2)
            self.assertTrue(.33<r['modelWh']<.76)
