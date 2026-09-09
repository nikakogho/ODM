import copy
import unittest
from simulation.scripts.plot_r13_monolithic_comparison import select


class MonolithicPlotTests(unittest.TestCase):
    def report(self):
        row=dict(mesh=32,dt=.001,duration=.001,failure=None,restart_exact=True,
                 trace=[dict(time=.001,omega_rad_s=1.,maximum_tension_N=40.,heat_J=.001,numerical_loss_J=.000001)])
        return dict(sources_unchanged=True,fixture_unchanged=True,source_manifest={'a':'b'},
                    method='monolithic-endpoint-coulomb-discrete-gradient',physical_parameters={'provisional':True},
                    tail_force_N=40.,amplitude_Nm=5.,rows=[row])

    def test_incomplete_cases_counted_and_not_presented_as_complete(self):
        report=self.report(); failed=copy.deepcopy(report['rows'][0]); failed['failure']='timeout'; report['rows'].append(failed)
        rows,excluded=select([report]); self.assertEqual(len(rows),1); self.assertEqual(excluded,1)
        with self.assertRaises(ValueError): select([report],.0005)

    def test_changed_sources_and_mixed_physics_rejected(self):
        report=self.report(); report['sources_unchanged']=False
        with self.assertRaises(ValueError): select([report])
        report=self.report(); other=self.report(); other['tail_force_N']=20.
        with self.assertRaises(ValueError): select([report,other])
        report['rows'][0]['trace'][0]['heat_J']=float('nan')
        with self.assertRaises(ValueError): select([report])


if __name__=='__main__': unittest.main()
