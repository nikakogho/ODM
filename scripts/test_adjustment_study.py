import itertools
import json
import unittest
from pathlib import Path

from scripts.adjustment_sheet import diagram
from scripts.adjustment_study import label, best_path, compare, presets


class AdjustmentTests(unittest.TestCase):
    def test_rendered_sheet_and_stored_grids(self):
        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / 'project/adjustment.json').read_bytes())
        for trial in data['comparisons']:
            self.assertEqual(sum(map(sum, trial['counts'])), data['n'])
            count, path = best_path(trial['counts'])
            self.assertEqual(count, trial['linked'])
            self.assertEqual(list(map(list, path)), trial['linked_path'])
            self.assertEqual(list(map(list, presets(trial['counts'], len(path)))), trial['presets'])
            self.assertGreaterEqual(trial['preset_n'], count)
        self.assertEqual(diagram(data), (root / 'desk/adjustment-sheet.svg').read_text(encoding='utf-8'))

    def test_frequent_pairs_are_distinct_and_break_ties_by_row(self):
        self.assertEqual(presets([[0, 3], [3, 4]], 2), [(1, 1), (1, 0)])
        self.assertEqual(presets([[0, 0], [2, 0]], 4), [(0, 1)])

    def test_rounding_including_ties(self):
        self.assertEqual([label(i, 0, 4, 3) for i in range(5)], [0, 1, 1, 2, 2])
        with self.assertRaises(ValueError):
            label(1, 2, 3, 9)

    def test_all_binary_three_by_three_grids_against_enumeration(self):
        for bits in itertools.product([0, 1], repeat=9):
            m = [bits[i:i+3] for i in (0, 3, 6)]
            totals = []
            for steps in itertools.combinations(range(4), 2):
                x = y = 0
                weight = m[0][0]
                for i in range(4):
                    x += i in steps
                    y += i not in steps
                    weight += m[y][x]
                totals.append(weight)
            best, path = best_path(m)
            self.assertEqual(best, max(totals))
            self.assertEqual(best, sum(m[y][x] for x, y in path))
            self.assertEqual(len(set(path)), 5)

    def test_inverted_pairs_are_incompatible_with_a_shared_increasing_scale(self):
        rows = [dict(weightkg=w, waistcircumference=x, waistbacklength=y)
                for w, x, y in [(600, 1, 9), (1200, 9, 1), (599, 1, 1), (1201, 1, 1)]]
        result = compare(rows)
        self.assertEqual(result['n'], 2)
        for trial in result['comparisons']:
            self.assertEqual(trial['linked'], 1)
            self.assertEqual(trial['preset_n'], 2)
            self.assertEqual(trial['diagonal'], 0)
            self.assertEqual(trial['distinct_pairs'], 2)
