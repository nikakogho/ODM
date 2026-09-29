import unittest
import json
from pathlib import Path
import numpy as np
from work.n09_route_development import route_clearance as screen


class Tests(unittest.TestCase):
    def test_segment_box_hits_and_misses(self):
        half=np.array([1.,1.,1.])
        for a,b,hit in [([-2,0,0],[2,0,0],True),([-2,2,0],[2,2,0],False),([0,0,0],[0,0,0],True),([2,0,0],[2,0,0],False),([-2,1,0],[2,1,0],True)]:
            self.assertEqual(screen.segment_box(np.array(a,float),np.array(b,float),half),hit)
    def test_saved_route_does_not_claim_complete_physical_clearance(self):
        # Historical source-bound geometry is intentionally not reconstructed
        # under the corrected barrel/rope-radius mapping.
        with self.assertRaisesRegex(ValueError,'Saved and reconstructed'):
            screen.inspect(Path('work/n09-routed-supported-initial16-v1/summary.json'))
        r=json.loads(Path('work/n09-routed-clearance-v2/summary.json').read_text())
        self.assertFalse(r['clearance_qualified']);self.assertIn('frame_guards',[x['component'] for x in r['intersections']])
        self.assertGreater(r['outlet']['radial_gap_m'],.05)
        self.assertGreater(abs(r['outlet']['axial_offset_m']),r['outlet']['drum_half_width_m'])


if __name__=='__main__':unittest.main()
