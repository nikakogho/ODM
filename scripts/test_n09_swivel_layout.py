import unittest,json,copy
from pathlib import Path
from work.n09_swivel_layout_screen import candidate,inspect
from work.n09_swivel_travel_screen import geometry_at


class Layout(unittest.TestCase):
    def test_only_named_unbought_envelopes_change_and_source_is_unchanged(self):
        c=json.loads(Path('work/n09-supported-wave-v2-free8/summary.json').read_text())['input'];before=copy.deepcopy(c);new=candidate(c,.04,.05)
        self.assertEqual(c,before);self.assertNotIn('left_guide_mount',[r['name'] for r in new['package']['components']])
        self.assertEqual(new['person'],c['person']);self.assertEqual(new['straps'],c['straps'])
        for row in new['package']['components']:
            if row['name'].startswith('right_'):self.assertEqual(row,next(x for x in c['package']['components'] if x['name']==row['name']))

    def test_original_conflicts_reproduced(self):
        c=json.loads(Path('work/n09-supported-wave-v2-free8/summary.json').read_text())['input']
        rows=inspect(candidate(c,0.,0.),[-30,0,30])
        self.assertIn('left_drum',rows[0]['hits']);self.assertEqual(rows[1]['hits'],[]);self.assertIn('left_carriage',rows[2]['hits'])

    def test_full_travel_rejects_the_nominal_only_candidate(self):
        c=json.loads(Path('work/n09-supported-wave-v2-free8/summary.json').read_text())['input'];short=geometry_at(c,.6)
        self.assertIn('left_traverse_belt_guard',inspect(candidate(short,.02,.05),[30])[0]['hits'])
        self.assertEqual(inspect(candidate(short,.04,.05),[30])[0]['hits'],[])

    def test_reference_geometry_is_preserved_at_eight_metres(self):
        c=json.loads(Path('work/n09-supported-wave-v2-free8/summary.json').read_text())['input'];new=geometry_at(c,8.)
        for a,b in zip(c['package']['components'],new['package']['components']):
            self.assertEqual(a['name'],b['name'])
            for x,y in zip(a['center_m'],b['center_m']):self.assertAlmostEqual(x,y,places=14)


if __name__=='__main__':unittest.main()
