"""Offline checks of the virtual geometry calculations."""

import unittest

from scripts import body_envelope as study


class EnvelopeTests(unittest.TestCase):
    def test_offset_sign_and_exact_touch(self):
        for x in (25, -25):
            self.assertEqual(study.gaps([720, 730, 740], 400, x, 10, 0),
                             {"min_gap_mm": -5, "nonpositive_n": 2})

    def test_distances_match_direct_interval_edges(self):
        for x in (-25, 0, 25):
            edges = (x - 251 - 10, x + 251 + 10)
            nearest = min(edges[0] - (-400 + 20), (400 - 20) - edges[1])
            self.assertEqual(study.gaps([502], 400, x, 10, 20)["min_gap_mm"], nearest)

    def test_vertical_translation_cannot_change_lateral_projection(self):
        rows = [dict.fromkeys(study.FIELDS, 100) for _ in range(2)]
        rows[0].update(chestheight=1400, buttockheight=900, chestbreadth=350)
        rows[1].update(chestheight=1200, buttockheight=450, waistdepth=210)
        cfg = study.pinned_json(study.CONFIG)
        def run(move):
            return study.analyse(rows, cfg, {"by_mass": [
                dict(equipment_kg=40, shift_in_row_spans=move)]})
        a, b = run(0), run(.25)
        self.assertNotEqual(a["layouts"], b["layouts"])
        self.assertEqual(a["projections"], b["projections"])
        self.assertEqual(a["ballast_box"]["either_exceeded_n"], 2)
        self.assertEqual(a["chest_to_buttock_mm"], [500, 750])
        self.assertEqual(a["both_rows_within_landmark_span_possible_n"], 1)

    def test_invalid_data_and_changed_bytes(self):
        with self.assertRaises(ValueError):
            study.gaps([0], 400, 0, 0, 0)
        with self.assertRaises(ValueError):
            study.sample(b"unverified", 2, "0" * 64)
