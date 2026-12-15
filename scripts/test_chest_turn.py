"""Check exception controls, paired counts and separation of thigh conflicts."""
import unittest

from scripts import chest_turn as study


class ChestTurn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_history(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['controls'],dict(drawings=5428,overlap=1,direct=3,newDirect=2))
        self.assertEqual((d['turnSamples'],d['recoveredHipCases'],d['changedLower']),(25,4,2))
        self.assertIsNone(d['loadedMovement'])
        self.assertIsNone(d['fitVerified'])

    def test_partitions(self):
        for name,total,apart in [('step',64,59),('turn',1600,1428)]:
            rows = self.data[name]
            for g in study.GRIDS:
                groups = [rows[k][g] for k in ('apart','overlap','disagree')]
                full = rows['all'][g]
                self.assertEqual(full['n'],total)
                self.assertEqual(sum(r['n'] for r in groups),total)
                self.assertEqual(rows['apart'][g]['n'],apart)
                for key in study.FIELDS:
                    for method in study.METHODS:
                        self.assertEqual(full[method][key],sum(r[method][key] for r in groups))
                    change = full['changed'][key]
                    self.assertEqual(full['direct'][key]-full['overlap'][key],change['added']-change['removed'])
                self.assertEqual(full['direct']['chest'],0)
                self.assertEqual(full['direct']['belt'],0)
                self.assertEqual(full['newPair']+full['lostPair'],0)
            self.assertEqual(rows['apart']['newBodyEither'],0)
            self.assertLessEqual(rows['apart']['sameBodyPair'],rows['apart']['otherBoth'])
        turns = self.data['turn']['apart']
        self.assertEqual(turns['clearedBoth'],1053)
        self.assertEqual([turns[g]['direct']['other'] for g in study.GRIDS],[90,96])

    def test_disagreement_and_repeated_frames(self):
        flags = dict.fromkeys(study.FIELDS,False)
        def sample(cross):
            return dict(thighs=cross,overlap=dict(flags,any=True,body=True),direct=dict(flags,other=True,body=True,any=True),
                        newPair=False,lostPair=False,bodyPairs=['A / B'])
        data = [{'28':[sample(False),sample(False),sample(True)],'56':[sample(False)]*3}]
        r = study.section(data,range(3))
        self.assertEqual(r['affectedApart'],1)
        self.assertEqual(r['apart']['sameBodyPair'],2)
        self.assertEqual(r['apart']['commonPairs'],{'A / B':2})
        self.assertEqual(r['disagree']['28']['n'],1)
        self.assertEqual(r['overlap']['otherBoth'],0)
