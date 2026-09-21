import copy,unittest
from scripts import handover_prefix_check as audit


class Tests(unittest.TestCase):
    def fixture(self):return dict(initial=dict(time=1.7),samples=[dict(time=1.7+i*.001,phase='guard',physical=[float(i)],modes=[0,0],numerical_defect=0.,projection_work=0.,decision=False) for i in range(13)])
    def test_decisions_can_change_but_physical_prefix_cannot(self):
        a=self.fixture();b=copy.deepcopy(a);b['samples'][-1]['decision']=True
        self.assertEqual(audit.compare(a,b)['exact_prefix_samples'],13)
    def test_corruption_and_truncation_rejected(self):
        a=self.fixture()
        for key in ('initial','time','physical','numerical_defect','missing'):
            b=copy.deepcopy(a)
            if key=='initial':b['initial']['time']=0.
            elif key=='missing':b['samples'].pop()
            else:b['samples'][5][key]=[99.] if key=='physical' else 99.
            with self.assertRaises(ValueError):audit.compare(a,b)


if __name__=='__main__':unittest.main()
