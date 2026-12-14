import json
import unittest
from scripts import shift_study as study


class ShiftStudy(unittest.TestCase):
    def test_bounds(self):
        data = study.m.read(study.OUTPUT)
        self.assertEqual(data['sources'],study.hashes())
        self.assertEqual(data['lower'],[0,-166.5,-185.02])
        self.assertEqual(data['upper'],[0,1,86.5])
        self.assertEqual(len(data['rows']),13)
        self.assertEqual([r['profile'] for r in data['rows'] if not r['excluded']],['short'])
        prior = study.m.read(study.light.OUTPUT)
        for r in data['rows']:
            self.assertEqual(len(r['limits']),6)
            for check in r['limits']:
                self.assertGreater(check['minimumShiftMm'],-23.05)
                self.assertLess(check['minimumShiftMm'],0)
                if r['profile'] in study.light.PROFILES:
                    old, = [v for v in prior['rows'] if v['profile']==r['profile'] and
                            v['gear']==30 and v['wearer']==check['wearer'] and
                            v['placedKg']==check['placedKg']]
                    self.assertGreater(old['passed'],0)

    def test_coverage(self):
        d = study.m.read(study.OUTPUT)
        items = study.m.read(study.light.packed.layout.OUTPUT)['cases'][1]['items']
        boxes = {v['index']:v for v in items if v['key'] in ('motor','limiter')}
        self.assertEqual(set(boxes),{0,1,4,5})
        low = [0,d['lower'][1],d['cutMm']]
        self.assertFalse(study.verify([],boxes,low,d['upper']))
        for r in d['rows']:
            for n in (28,56):
                entry, = [e for e in d['proof'] if e['profile']==r['profile'] and e['mesh']==n]
                self.assertEqual(study.verify(entry['points'],boxes,low,d['upper']),r['excluded'])

    def test_rebuild(self):
        self.assertEqual(json.loads(json.dumps(study.report())),study.m.read(study.OUTPUT))
