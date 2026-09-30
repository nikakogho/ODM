import unittest
from scripts import compare_n10_fault_service as a,test_n10_service_compare as fixture


class Tests(unittest.TestCase):
    def pair(self):
        x,y=fixture.Tests().pair()
        for d in (x,y):
            d.update(scenario='no_release',verified=True,passed=False,expected_response=True,outcome=a.OUTCOMES['no_release'],peak_material_deviation_m=0.)
            d['checks'].update({k:True for k in a.NUMERICAL});d['checks']['release_confirmed']=False
            d['frames'][-1]['isolated']=True
        return x,y

    def test_declared_synthetic_fault_fixture_and_changed_motion(self):
        x,y=self.pair();self.assertTrue(a.compare(x,y)['passed'])
        y['samples'][100]['paid_length_m']=.001;self.assertFalse(a.compare(x,y)['passed'])

    def test_false_success_and_missing_physical_outcome_rejected(self):
        for name in ('passed','verified','outcome','holding','motion'):
            x,y=self.pair()
            if name=='passed':y['passed']=True
            elif name=='verified':y['verified']=False
            elif name=='outcome':y['outcome']='brake_only_hold'
            elif name=='holding':y['frames'][-1]['isolated']=False
            else:y['peak_material_deviation_m']=float('nan')
            with self.assertRaises(ValueError):a.compare(x,y)


if __name__=='__main__':unittest.main()
