"""Cross-check the complete second recording and both raw-frame sampling clocks."""
import unittest
from unittest.mock import patch

from scripts import nine_second as study


class SecondSchedule(unittest.TestCase):
    def test_coverage(self):
        schedule = study.read('project/pack-frames.json')['schedule']
        fixtures = []
        for clip,counts in schedule.items():
            selected = list(range(0,counts['total'],12))[:counts['scheduled']]
            unselected = [i for i in range(counts['total']) if i%12][:counts['between']]
            fixtures.extend((clip,i,i) for i in sorted(selected+unselected))
        with patch.object(study.motion.markers.run,'frames',return_value=(schedule,fixtures)):
            prefix,times,poses,scheduled = study.inputs()
            self.assertEqual((len(prefix),len(scheduled)),(313,349))
            self.assertEqual(times,poses)
            self.assertEqual([times[i] for i in scheduled],list(range(0,349*12,12)))
            fixtures[-1] = fixtures[-2]
            with self.assertRaisesRegex(ValueError,'Changed recording times'):
                study.inputs()


class SecondResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_recording(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['clip'],'01_04')
        self.assertEqual((d['totalTimes'],d['incomplete']),(4298,116))
        for k in ('fourthMarker','loadedMotion','fitVerified'):
            self.assertIsNone(d[k])
        for k,n in [('scheduled',349),('between',3833),('full',4182),('firstScheduled',313)]:
            self.assertEqual((d[k]['times'],d[k]['samples']),(n,n*13))

    def test_bottom_boxes(self):
        a = self.data['agreement']
        self.assertEqual(a['joint']['drawings'],127)
        self.assertEqual(a['joint']['times'],73)
        self.assertEqual((a['joint']['runs'],a['joint']['missedRuns'],a['joint']['longest']),(27,12,42))
        for mode in study.motion.MODES:
            self.assertEqual(a[mode]['pairs'],{'0 / Waist':10,'1 / Waist':127,'1 / R back':17})
            self.assertEqual(a[mode+'Only']['any']['drawings'],0)
            self.assertEqual(a[mode]['consistent']['byShape']['heavy'],73)

    def test_old_schedule_and_pairs(self):
        d = self.data
        for mode in study.motion.MODES:
            full = d['full'][mode]
            r = d['agreement'][mode]
            self.assertEqual(r['consistent']['drawings'],full['both'])
            self.assertEqual(r['any']['drawings'],full['either'])
            self.assertEqual(r['consistent']['sampled'],d['scheduled'][mode]['both'])
            self.assertEqual(r['consistent']['between'],d['between'][mode]['both'])
            self.assertEqual(d['firstScheduled'][mode]['both']+d['scheduled'][mode]['both'],25)
            self.assertLessEqual(r['samePair']['drawings'],r['consistent']['drawings'])
            self.assertLessEqual(r['consistent']['missedRuns'],r['consistent']['runs'])
            for grid in ('28','56'):
                current = full[grid]
                for k in ('body','belt','other','any'):
                    self.assertEqual(current[k],d['scheduled'][mode][grid][k]+d['between'][mode][grid][k])
                self.assertEqual(current['any'],d['full'][grid]['shared']+d['full'][grid][mode+'Only'])
                self.assertLessEqual(current['any'],current['body']+current['belt']+current['other'])
