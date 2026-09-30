import copy
import unittest
from scripts import compare_n10_power_loss as compare,test_n10_service_compare as fixture


class PowerLossCompare(unittest.TestCase):
    def pair(self):
        # Synthetic observations solely test the acceptance tool.
        a,b=fixture.Tests().pair()
        for d in (a,b):
            before=dict(drive=dict(pneumatic_control=dict(powered=True),inverter_state=dict(powered=True,diode_sign=0),current_A=-40.))
            after=copy.deepcopy(before);after['drive']['pneumatic_control']['powered']=False;after['drive']['inverter_state']['powered']=False
            d.update(case='combined_loss',completed=True,complete_samples=True,terminal=None,sources_unchanged=True,
                     checkpoint_sha256='synthetic',injected=True,fault_join=dict(time_s=.8,before=before,after=after))
            d['samples']=d['samples'][40:131]
        return a,b

    def test_numerical_agreement_not_physical_success(self):
        a,b=self.pair();self.assertTrue(compare.compare(a,b)['passed'])
        b['samples'][40]['current_A']+=1.
        self.assertFalse(compare.compare(a,b)['passed'])

    def test_no_reset_at_fault(self):
        a,b=self.pair();b['fault_join']['after']['drive']['current_A']=0.
        with self.assertRaises(ValueError):compare.compare(a,b)

    def test_missing_samples_and_nonfinite_values(self):
        for case in ('missing','clock','energy','failure','sources'):
            a,b=self.pair()
            if case=='missing':b['samples'].pop()
            elif case=='clock':b['samples'][0]['time_s']=float('nan')
            elif case=='energy':b['frames'][0]['energy_error_J']=float('inf')
            elif case=='failure':b['failure']='retained failure'
            else:b['sources_unchanged']=False
            with self.subTest(case=case),self.assertRaises(ValueError):compare.compare(a,b)


if __name__=='__main__':unittest.main()
