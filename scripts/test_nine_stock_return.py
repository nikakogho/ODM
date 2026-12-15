"""Offline checks of the contact intervals and wall thresholds for the tall return."""
from math import cos, sin
import unittest

from scripts import nine_stock_return as study


class GapControls(unittest.TestCase):
    events = [dict(s=t,mode=m) for t,m in (
        (0,'stick'),(.7,'slide'),(.75,'free'),(21.25,'slide'),(21.26,'stick'),
        (21.262,'free'),(21.266,'slide'),(21.3,'free'),(21.3005,'stick'))]

    def test_initial_lift_excluded_and_brief_losses_kept(self):
        self.assertEqual(study.gaps(self.events[:5]),[])
        first,second = study.gaps(self.events)
        self.assertAlmostEqual(first,4.)
        self.assertAlmostEqual(second,.5)

    def test_open_loss_is_not_a_completed_interval(self):
        for records in (self.events[:-1],self.events[:3],self.events+[self.events[-1]]):
            with self.assertRaises(ValueError):
                study.gaps(records)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.motion = study.read('project/nine-stock-motion.json')
        cls.model, = [c['model'] for c in study.read('project/posture-path.json')['cases']
                      if (c['profile'],c['kg'])==('tall',120)]

    def pairs(self):
        for row in self.data['rows']:
            for name,source in (('original','control'),('lighter','rows')):
                ref, = [r for r in self.motion[source] if r['dt']*1000==row['stepMs']]
                yield row[name],ref

    def test_grid_sources_and_stops(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['rangeValidated'])
        self.assertCountEqual([r['stepMs'] for r in self.data['rows']],[.25,.5])
        previous = [r for r in study.read('project/nine-tall-motion.json')['rows']
                    if r['kg']==120 and r['case']=='revised']
        self.assertCountEqual(self.motion['control'],previous)
        hashes = set()
        for item,ref in self.pairs():
            self.assertEqual(item['rawHash'],ref['rawHash'])
            hashes.add(item['rawHash'])
            for field in ('stop','endS'):
                self.assertEqual(item[field],ref['summary'][field])
            if ref.get('pause'):
                self.assertEqual(item['minHoldWallN'],ref['pause']['minWallN'])
            else:
                self.assertIsNone(item['minHoldWallN'])
        self.assertEqual(len(hashes),4)

    def test_completed_hold_separate_from_flat_target(self):
        for row in self.data['rows']:
            old,new = row['original'],row['lighter']
            self.assertEqual((old['stop'],old['endS']),('No unique final equilibrium',22))
            self.assertIsNone(old['complete'])
            self.assertLess(old['trueMarginMm'],0)
            self.assertLess(old['inferredMarginMm'],0)
            self.assertEqual((new['stop'],new['endS']),(None,24))
            self.assertGreater(new['trueMarginMm'],0)
            self.assertGreater(new['minHoldWallN'],0)
            done = new['complete']
            ref, = [r for r in self.motion['rows'] if r['dt']*1000==row['stepMs']]
            landing = ref['summary']['landing']
            self.assertEqual(done['holdTicks'],round(1000/row['stepMs'])+1)
            self.assertEqual(done['holdTicks'],ref['pause']['count'])
            self.assertEqual(done['firstEdge'],landing['first']['edge'])
            self.assertEqual(done['maxGapAfterWindowMm'],landing['maxGapAfterWindowMm'])
            for shift in landing['edgeShiftMm']:
                self.assertAlmostEqual(done['edgeShiftMm'],shift)
            # Only one tip reaches the wall at this final shift.
            a,b = sorted(self.data['boundariesM'])
            self.assertLess(done['edgeShiftMm'],1000*(b-a))
            force = done['edgeShiftMm']*self.model['stiffness']/1000
            self.assertAlmostEqual(done['finalWallN'],force,places=8)
            self.assertGreaterEqual(done['finalWallN'],new['minHoldWallN'])
            for name in ('peakReturnLoadN','maxSlideMps','minHoldLoadN','maxHoldLoadN',
                         'maxTrackMm','maxCurrentA','maxBusA'):
                self.assertEqual(done[name],ref['stats'][name])

    def test_wall_thresholds_in_rear_edge_coordinates(self):
        m = self.model
        self.assertEqual(m['stiffness'],self.data['stiffnessNPerM'])
        # With a flat sole, convert the tip and joint separately to the
        # forward coordinate, then express first contact at the rear edge.
        def forward(v):
            return v[0]*sin(m['flat'])+v[1]*cos(m['flat'])

        joint = forward(m['lower'])
        boundaries = sorted(m['wall']-forward(tip)+joint+m['sole'][0][1] for tip in m['tips'])
        for got,want in zip(sorted(self.data['boundariesM']),boundaries,strict=True):
            self.assertAlmostEqual(got,want,places=11)
        for item,ref in self.pairs():
            reading = ref['reading']
            self.assertEqual(item['locationM'],reading['location'])
            self.assertEqual(item['inferredM'],reading['usedM'])
            actual, = [t for t in ref['positionCheck']['actual'] if t['mode']=='flat']
            inferred, = [t for t in reading['targets'] if t['pose']['mode']=='flat']
            self.assertAlmostEqual(item['trueWallN'],actual['wallN'],places=8)
            self.assertAlmostEqual(item['inferredWallN'],sum(inferred['pose']['rows']),places=8)
            for label,x in (('true',reading['location']),('inferred',reading['usedM'])):
                self.assertAlmostEqual(item[label+'MarginMm'],1000*(x-boundaries[0]),places=8)
                force = m['stiffness']*sum(max(0,x-limit) for limit in boundaries)
                self.assertAlmostEqual(item[label+'WallN'],force,places=8)

    def test_gap_times_match_event_log_and_saved_ticks(self):
        for item,ref in self.pairs():
            summary = ref['summary']
            self.assertEqual(item['firstTouchS'],summary['firstS'])
            events = ref['events']
            intervals = [[round(a['s']/ref['dt']),round(b['s']/ref['dt'])]
                         for a,b in zip(events,events[1:])
                         if a['s']>summary['firstS'] and a['mode']=='free']
            self.assertNotEqual(events[-1]['mode'],'free')
            self.assertEqual(intervals,summary['gaps'])
            for ms,(a,b) in zip(item['gapsMs'],intervals,strict=True):
                self.assertAlmostEqual(ms,1000*(b-a)*ref['dt'],places=8)
            self.assertAlmostEqual(item['freeMs'],summary['freeMs'],places=8)
            self.assertAlmostEqual(item['freeMs'],sum(item['gapsMs']),places=8)


if __name__=='__main__':
    unittest.main()
