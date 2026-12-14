import json
import unittest

from scripts import shared_travel as travel


class TestTravel(unittest.TestCase):
    def test_initial_offsets_cancel(self):
        def point(t, left, right):
            return dict(elapsed_i2_2c_s=t, left_paid_length_m=left, right_paid_length_m=right,
                        left_retrieval_speed_m_per_s=0, right_retrieval_speed_m_per_s=0,
                        left_tension_n=50, right_tension_n=51)

        first, second = point(0, 4, 3), point(1, 3, 2)
        self.assertEqual(travel.project([first, second])['maxPerSideErrorMm'], 0)
        result = travel.project([first, second, point(2, 2, 1.5)])
        self.assertEqual(result['maxPerSideErrorMm'], 250)
        self.assertEqual(result['worstAtS'], 2)
        self.assertEqual(result['maxTensionGapN'], 1)

    def test_nominal_archive(self):
        data = json.loads((travel.replay.ROOT / travel.OUTPUT).read_bytes())
        self.assertFalse(data['sharedDriveTested'])
        self.assertEqual(sum(r['samples'] for r in data['rows']), 4755)
        self.assertLess(max(r['maxTravelGapMm'] for r in data['rows']), .001)
        records = travel.replay.motion.verified(travel.replay.SUMMARY, travel.replay.SUMMARY_SHA)['rows']
        self.assertEqual([r['trajectory_hash'] for r in records], [r['trace'] for r in data['rows']])
        if all((travel.replay.TRACES / r['trace_file']).is_file() for r in records):
            self.assertEqual(data, travel.report())
