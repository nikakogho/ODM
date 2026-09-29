import copy,unittest
from scripts.n07_trace import join_frames


class Tests(unittest.TestCase):
    def fixture(self):
        a=dict(time=0.,q=[1.,2.],v=[0.,.1],circuit=[0.,50.]);b={**a,'time':1.};c={**b,'time':2.}
        return [a,b],[b,c]

    def test_identical_join_is_one_clock_without_duplicate_frame(self):
        a,b=self.fixture();out=join_frames(a,b);self.assertEqual([r['time'] for r in out],[0.,1.,2.])

    def test_any_physical_reset_or_clock_gap_is_rejected(self):
        for field in ('q','v','circuit'):
            a,b=self.fixture();b=copy.deepcopy(b);b[0][field][0]+=.001
            with self.assertRaisesRegex(ValueError,'reset'):join_frames(a,b)
        a,b=self.fixture();b=copy.deepcopy(b);b[0]['time']+=.01
        with self.assertRaisesRegex(ValueError,'Clock'):join_frames(a,b)


if __name__=='__main__':unittest.main()
