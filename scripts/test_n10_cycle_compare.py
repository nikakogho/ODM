import copy
import unittest
from scripts import compare_n10_service_cycle as a,test_n10_sink_service_compare as fixture


class Tests(unittest.TestCase):
    def pair(self):
        docs=fixture.Tests().pair()
        for d in docs:
            p=a.timing.Schedule(motion_duration_s=1.5,settle_s=.9)
            d.update(profile=vars(p),transfer=dict(profile=vars(p),unload_at_s=3.,isolated_at_s=3.3,allowance_s=1.),
                start_s=0.,end_s=4.,prior=copy.deepcopy(d['initial']),parent_checkpoint_sha256=None,physical_energy_reference_J=1.,
                cycle_index=0,initial_variant=None,controller_loss_fraction=.06)
            for r in d['frames']+d['samples']:r.update(modes=[0,0],isolated=False)
        return docs
    def test_matching_actual_cycle(self):
        x,y=self.pair();self.assertTrue(a.compare(x,y)['passed'])
    def test_actual_authorization_and_endpoint_checked(self):
        x,y=self.pair();y['transfer']['unload_at_s']+=.0002;y['transfer']['isolated_at_s']+=.0002;y['end_s']+=.0002;y['frames'][-1]['time_s']+=.0002
        self.assertFalse(a.compare(x,y)['passed'])
        x,y=self.pair();y['frames'][-1]['current_A']=1.
        self.assertFalse(a.compare(x,y)['passed'])
    def test_missing_sample_wrong_parent_or_controller_rejected(self):
        for key in ('samples','parent_checkpoint_sha256','controller_loss_fraction','prior'):
            x,y=self.pair()
            if key=='samples':y['samples'].pop(20)
            elif key=='parent_checkpoint_sha256':y[key]='other'
            elif key=='controller_loss_fraction':y[key]=.12
            else:y[key]['changed']=True
            with self.subTest(key=key),self.assertRaises(ValueError):a.compare(x,y)
    def test_failure_and_insufficient_hold_never_compared_as_success(self):
        x,y=self.pair();y['passed']=False
        with self.assertRaises(ValueError):a.compare(x,y)

    def test_controller_policy_and_memory_checked(self):
        x,y=self.pair();y['controller']='integral'
        with self.assertRaises(ValueError):a.compare(x,y)
        x,y=self.pair()
        for d in (x,y):d.update(controller='integral',controller_parameters={'ki':4000.},controller_samples=[dict(time_s=t,integral_N=0.) for t in (0.,.01)])
        self.assertTrue(a.compare(x,y)['passed'])
        y['controller_samples'][-1]['integral_N']=.002
        self.assertFalse(a.compare(x,y)['passed'])
        y['controller_samples'][-1]['time_s']=.012
        with self.assertRaises(ValueError):a.compare(x,y)
        x,y=self.pair();y['transfer']['isolated_at_s']=3.5
        with self.assertRaises(ValueError):a.compare(x,y)


if __name__=='__main__':unittest.main()
