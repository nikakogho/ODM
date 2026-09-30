import copy
import unittest
from scripts import compare_n10_sink_service as a,test_n10_service_compare as fixture


class Tests(unittest.TestCase):
    def pair(self,terminal=False):
        x,y=fixture.Tests().pair()
        for d in (x,y):
            d.update(terminal='bus_overvoltage' if terminal else None,condition='healthy',profile={'motion_duration_s':1.5,'settle_s':.9},requested_end_s=4.,duration_s=1.234 if terminal else 4.,initial_thermal_offset_J=0.,checks=dict(sources_unchanged=True,energy=True,completed=not terminal),passed=not terminal,travel_m=.4)
            d['samples']=[dict(copy.deepcopy(d['samples'][0]),time_s=i*.01) for i in range(124 if terminal else 401)]
            d['frames']=[dict(copy.deepcopy(d['samples'][0]),kind='initial'),dict(copy.deepcopy(d['samples'][-1]),time_s=d['duration_s'],kind='bus_overvoltage' if terminal else 'interval')]
        return x,y

    def test_complete_and_terminal_are_distinct_verdicts(self):
        for terminal in (False,True):
            x,y=self.pair(terminal);r=a.compare(x,y)
            self.assertTrue(r['passed']);self.assertFalse(r['hardware_safe'])
            self.assertEqual(r['outcome'],'agreement_on_domain_failure' if terminal else 'agreement_on_supported_mission')
            if terminal:self.assertFalse(x['passed'])

    def test_actual_terminal_state_and_time_are_compared(self):
        x,y=self.pair(True);y['frames'][-1]['current_A']=1.
        self.assertFalse(a.compare(x,y)['passed'])
        x,y=self.pair(True);y['duration_s']+=.001;y['frames'][-1]['time_s']+=.001
        self.assertFalse(a.compare(x,y)['passed'])

    def test_missing_prefix_and_changed_conditions_rejected(self):
        for key in ('samples','source','condition','failure','terminal','clock','energy','initial_energy'):
            x,y=self.pair(True)
            if key=='samples':y['samples'].pop(40)
            elif key=='source':y['checks']['sources_unchanged']=False
            elif key=='condition':y['condition']='full_battery'
            elif key=='failure':y['failure']='numerical failure'
            elif key=='terminal':y['terminal']='unknown'
            elif key=='clock':y['samples'][3]['time_s']=float('nan')
            elif key=='energy':y['frames'][-1]['energy_error_J']=float('inf')
            else:y['initial_thermal_offset_J']=42750.
            with self.subTest(key=key),self.assertRaises(ValueError):a.compare(x,y)

    def test_incomplete_nonterminal_does_not_pass(self):
        x,y=self.pair();y['passed']=False
        with self.assertRaises(ValueError):a.compare(x,y)


if __name__=='__main__':unittest.main()
