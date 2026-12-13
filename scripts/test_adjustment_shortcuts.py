"""Replay held-out shortcut scores from aggregate grids, without network access."""
from collections import Counter
import json
import unittest

from scripts import adjustment_shortcuts as study
from scripts.adjustment_study import presets


def grid_rank(hist):
    grid = [[hist.get(f"{letter}{row}", 0) for letter in "ABCDEFGHI"]
            for row in range(1, 10)]
    return [chr(65+x)+str(y+1) for x, y in presets(grid, 81)]


class ShortcutTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((study.ROOT / "project/adjustment-shortcuts.json")
                               .read_text(encoding="utf-8"))

    def test_saved_report(self):
        self.assertEqual(study.report(self.data["folds"]), self.data)
        self.assertEqual(self.data["primary"]["n"], 5428)
        self.assertEqual(self.data["sensitivity"]["n"], 5424)
        self.assertEqual(self.data["sensitivity"]["changed"], 273)

    def test_partition_uses_original_indices(self):
        rows = [{"weightkg": w} for w in (599, 600, 1200, 1201, *range(610, 735))]
        for name in study.FILES:
            folds = study.split(name, rows)
            self.assertEqual(folds, study.split(name, rows))
            self.assertEqual(sorted(i for f in folds for i in f), [1, 2, *range(4, len(rows))])
            self.assertLessEqual(max(map(len, folds))-min(map(len, folds)), 1)

    def test_range_is_training_only(self):
        folds = [[(688, 353), (800, 400)], [(700, 380), (1300, 540)]]
        d = study.aggregates(folds)[0]
        self.assertEqual(d["trainBoundsMm"], [[700, 1300], [380, 540]])
        self.assertEqual(d["outside"], 1)
        self.assertEqual(sum(d["localTest"].values()), 1)
        self.assertIsNone(study.pair((688, 353), d["trainBoundsMm"]))
        self.assertEqual(study.pair((1, 1), [[0, 16], [0, 16]]), "B2")

    def test_ties_and_unseen_pairs(self):
        train, test = {"C5": 1, "A6": 1}, {"I9": 2, "A6": 1}
        self.assertEqual(study.ranked(train), ["C5", "A6"])
        out = study.evaluate([(train, test)])
        self.assertEqual(out["rows"][1]["hits"], 0)
        self.assertEqual(out["rows"][-1]["selections"], 5)
        self.assertIsNone(out["thresholds"][0]["k"])

    def test_independent_recount(self):
        folds = self.data["folds"]
        for key in ("primary", "sensitivity"):
            block = self.data[key]
            hit_counts = [0]*82
            for i, fold in enumerate(folds):
                if key == "primary":
                    train = Counter()
                    for j, other in enumerate(folds):
                        if j != i:
                            train.update(other["frozenTest"])
                    test = fold["frozenTest"]
                else:
                    train, test = fold["localTrain"], fold["localTest"]
                rank, hindsight = grid_rank(train), grid_rank(test)
                self.assertEqual(sum(train.values()) + sum(fold["frozenTest"].values()), 5428)
                self.assertEqual(sum(test.values()), block["foldN"][i])
                for k in range(82):
                    hit_counts[k] += sum(test.get(p, 0) for p in rank[:k])
                for row in block["rows"]:
                    k = row["k"]
                    self.assertEqual(row["foldHits"][i], sum(test.get(p, 0) for p in rank[:k]))
                    self.assertEqual(row["foldOverlap"][i], len(set(rank[:k]) & set(hindsight[:k])))
            self.assertEqual(hit_counts, sorted(hit_counts))
            for row in block["rows"]:
                self.assertEqual(row["hits"], hit_counts[row["k"]])
                self.assertGreaterEqual(row["hindsightHits"], row["hits"])
                self.assertEqual(row["selections"], row["hits"] + 2*row["presetMisses"])
            for target in block["thresholds"]:
                threshold = block["n"]*target["percent"]/100
                self.assertLess(hit_counts[target["k"]-1], threshold)
                self.assertGreaterEqual(hit_counts[target["k"]], threshold)

    def test_reject_grid_drift(self):
        fold = self.data["folds"][0]
        fold["frozenTest"]["C5"] -= 1
        fold["frozenTest"]["D5"] += 1
        with self.assertRaisesRegex(ValueError, "recover"):
            study.report(self.data["folds"])
