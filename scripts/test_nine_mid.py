"""Offline checks of the 90 kg tall drawing and its unchanged wall criterion."""
import unittest

from scripts import nine_mid as study, test_nine_tall as prior


class Midpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.static = cls.report['static']
        cls.rows = cls.report['rows']
        cls.outer = [r for r in study.read('project/nine-tall-motion.json')['rows']
                     if r['case']=='revised']

    def test_grid_and_source_identity(self):
        d = self.report
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['kg'],d['shape']),(90,'tall'))
        for k in ('physicalFit','pricedDrive','rangeValidated'):
            self.assertIsNone(d[k])
        self.assertCountEqual([r['dt'] for r in self.rows], [.00025,.0005])
        self.assertEqual({r['kg'] for r in self.outer}, {60,120})
        archived = study.read('project/nine-return-matrix.json')['rows']
        controls = [r for r in archived if r['shape']=='tall' and not r['diagnostic']]
        self.assertEqual(d['controls'],controls)
        self.assertCountEqual([(r['kg'],r['stepMs']) for r in controls],
                              [(60,.25),(60,.5),(120,.25),(120,.5)])
        for r in controls:
            self.assertEqual(r['gearKg'],self.static['gearKg'])
            self.assertEqual(r['endS'],22 if r['kg']==120 else 24)
            if r['kg']==120:
                self.assertIsNone(r['minWallN'])
        for key in ('ascentHash','rawHash'):
            unique = {r[key] for r in self.rows}
            self.assertEqual(len(unique),2)
            self.assertTrue(unique.isdisjoint(r[key] for r in self.outer))
            for digest in unique:
                self.assertRegex(digest,r'^[0-9a-f]{64}$')

    def test_mass_transfer(self):
        s = self.static
        self.assertEqual((s['kg'],s['case'],s['order'],s['stepMm'],s['planeMm']),
                         (90,'revised','LBD',10,160))
        old, = [r for r in study.read('project/nine-pack.json')['rows']
                if (r['kg'],r['shape'],r['pairKg'])==(90,'tall',8.56)]
        self.assertIsNone(old['stop'])
        for k in ('upperKg','lowerKg','gearKg'):
            self.assertAlmostEqual(s[k],old[k],places=10)
        self.assertAlmostEqual(s['upperKg']+s['lowerKg'],90+s['gearKg'])
        self.assertAlmostEqual(s['gearKg'],30+1.56+3.2*.45359237-2.5)
        # The drive and pack move up, the brakes move down. Both shift inward.
        moving = 2*1.42+3.2*.45359237
        moments = (.153*moving-.1554*8.56, .01*(moving+8.56))
        for before,after,delta in zip(old['upper'],s['upper'],moments,strict=True):
            self.assertAlmostEqual(s['upperKg']*(after-before),delta,places=11)
        for row in self.outer:
            for key in ('planeMm','stepMm','order','gearKg'):
                self.assertEqual(row[key],s[key])

    def test_reverse_reading(self):
        s = self.static
        self.assertIsNone(s['stop'])
        self.assertGreater(s['heelMm'],0.)
        self.assertEqual(s['start']['mode'],'flat')
        self.assertEqual(s['full']['loadN'],0.)
        self.assertEqual(s['full']['targetStop'],'No stationary contact')
        self.assertEqual(s['outbound']['targetStop'],'No stationary contact')
        self.assertEqual(s['outbound']['mode'],'slide')
        self.assertAlmostEqual(s['outbound']['loadN'],s['reverse']['loadN'])
        for key in ('start','outbound','full','reverse'):
            self.assertLess(max(s[key]['linear'],s[key]['angular']),1e-6)
        back = s['reverse']
        self.assertTrue(back['stationary'])
        self.assertEqual((back['mode'],back['lineShare']),('stick',.995))
        self.assertAlmostEqual(back['loadN'],.005*9.80665*(90+s['gearKg']))
        self.assertIsNone(back['targetStop'])
        self.assertGreater(back['wallN'],0.)
        self.assertAlmostEqual(s['referenceM']*1000,back['paidMm'])
        self.assertAlmostEqual((s['referenceM']-s['matchM'])*1000,back['changeMm'])
        for test in back['pitch']:
            self.assertTrue(test['uniqueWithWall'])
            self.assertLess(abs(test['positionErrorMm'][0]),1e-7)

    def test_body_and_reference(self):
        s = self.static
        for row in self.rows:
            for k in ('kg','case','order','planeMm','stepMm','gearKg','referenceM','matchM'):
                self.assertEqual(row[k],s[k])
            body = row['body']
            self.assertEqual((body['ratio'],body['capacityAh']), (16,9))
            self.assertAlmostEqual(body['totalKg'],90+s['gearKg'])
            self.assertEqual(body['movingKg'],body['totalKg'])
            self.assertAlmostEqual(body['upperKg'],s['upperKg'])
            self.assertAlmostEqual(body['lowerKg'],s['lowerKg'])
            self.assertEqual(body['upperCentre'],[0.,*s['upper']])
            for a,b in zip(body['upperInertia'],s['upperInertia'],strict=True):
                self.assertAlmostEqual(a,b,places=10)
            self.assertAlmostEqual(row['events'][0]['loadN'],s['start']['loadN'],delta=1e-6)
            self.assertEqual(row['target']['groundN'],s['reverse']['loadN'])
            self.assertEqual(row['target']['mode'],s['reverse']['mode'])

    # Apply exactly the same contact loss, truncated run and hold checks as
    # the 60 and 120 kg tall runs. No extra solver work required.
    test_steps_and_interruptions = prior.TallMotion.test_steps_and_interruptions

    def test_hold_matrix(self):
        matrix = self.report['matrix']
        self.assertCountEqual([m['stepMs'] for m in matrix], [.25,.50])
        for r in self.rows:
            dt = r['dt']
            entry, = [m for m in matrix if m['stepMs']==dt*1000]
            self.assertEqual((entry['kg'],entry['shape'],entry['diagnostic']),(90,'tall',False))
            self.assertEqual(entry['gearKg'],r['gearKg'])
            s,hold = r['summary'], r['hold']
            for field in ('endS','freeMs'):
                self.assertEqual(entry[field],s[field])
            self.assertEqual(entry['minFloorPercent'],s['lowPercent'])
            self.assertEqual(entry['maxFloorPercent'],s['highPercent'])
            if s['stage']=='complete':
                self.assertEqual(r['prefixChecked'],481)
                self.assertEqual(hold['count'],round(1/dt)+1)
                self.assertEqual(entry['minWallN'],hold['minWallN'])
                initial = r['events'][0]['loadN']
                extrema = [r['stats'][k] for k in ('minHoldLoadN','maxHoldLoadN')]
                self.assertAlmostEqual(hold['maxLoadErrorN'],max(abs(x-initial) for x in extrema))
            elif s['stage'] in ('reading','ascent'):
                self.assertIsNone(r['prefixChecked'])
                self.assertIsNone(hold)
                self.assertIsNone(entry['minWallN'])
                self.assertIsNone(entry['minFloorPercent'])

    def test_final_position_checks(self):
        for row in self.rows:
            p,reading,s = row['positionCheck'],row['reading'],row['summary']
            if 'usedM' not in reading:
                self.assertIsNone(p)
                self.assertTrue(s['stop'])
                continue
            self.assertAlmostEqual(s['positionErrorMm'],1000*(reading['usedM']-reading['location']))
            self.assertAlmostEqual(p['staticReverse']['finalPaidMm'],
                                   self.static['reverse']['finalEstimateMm'])
            for t,check in zip(reading['targets'],p['inferred'],strict=True):
                self.assertEqual(t['pose']['mode'],check['mode'])
                self.assertAlmostEqual(sum(t['pose']['rows']),check['wallN'])
                self.assertEqual(t['reasons'],check['reasons'])
                self.assertAlmostEqual(t['paidMm'],check['paidMm'])
            for key in ('actual','inferred'):
                for t in p[key]:
                    self.assertEqual('off wall' in t['reasons'],t['wallN']<=0)
            usable = [t for t in p['inferred'] if not t['reasons']]
            if s['stage']=='complete':
                self.assertEqual(len(usable),1)
                self.assertGreater(usable[0]['wallN'],0.)
                self.assertAlmostEqual(usable[0]['paidMm'],reading['estimateMm'])
            elif s['stop']=='No unique final equilibrium':
                self.assertNotEqual(len(usable),1)
                self.assertNotIn('estimateMm',reading)


if __name__=='__main__':
    unittest.main()
