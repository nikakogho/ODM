import unittest
import numpy as np
from scripts.compare_receiver_settling import compare


def cases():
    rows=[]
    for cells,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
        y=np.zeros(36+6*cells+20).tolist()
        rows.append(dict(cells=cells,tolerance=tol,initial=y,probe_passed=True,samples=[dict(time=.72+.02*i,physical=y.copy(),speeds=dict(person=0.,equipment=0.,terminal=0.,payout=0.)) for i in range(40)]))
    return rows


class Tests(unittest.TestCase):
    def test_identical(self):self.assertTrue(all(compare(cases())['checks'].values()))
    def test_receiver_position_difference(self):
        rows=cases();rows[0]['samples'][10]['physical'][18]=.001
        self.assertFalse(compare(rows)['checks']['spatial_position'])
    def test_orientation_difference(self):
        rows=cases();rows[0]['samples'][5]['physical'][3]=.001
        self.assertFalse(compare(rows)['checks']['spatial_rotation'])
    def test_temporal_and_parent_failure(self):
        rows=cases();rows[2]['samples'][4]['physical'][7]=.001;rows[0]['probe_passed']=False
        result=compare(rows);self.assertFalse(result['checks']['temporal']);self.assertFalse(result['checks']['probes'])


if __name__=='__main__':unittest.main()
