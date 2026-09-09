import unittest
from simulation.scripts.combine_r1303_fixtures import checked_row


class FixtureUnionTests(unittest.TestCase):
    def report(self):
        return dict(sources_unchanged=True,source_fixture_unchanged=True,rows=[dict(mesh=8,failure=None,target_tail_force_N=40.,
                    positions=[[2.,0.,0.],[2.,0.,1.000016],[2.,0.,2.000032]],reference_lengths=[1.,1.])])

    def test_rechecks_the_selected_force_balance(self):
        result=checked_row(self.report(),8)
        self.assertLess(result['rechecked_loaded_free_force_residual_N'],1e-6)
        report=self.report(); report['rows'][0]['positions'][-1][-1]+=.001
        with self.assertRaises(ValueError): checked_row(report,8)

    def test_failed_or_unbound_or_wrong_load_parent_rejected(self):
        for mutate in (lambda r:r.update(sources_unchanged=False),lambda r:r['rows'][0].update(failure='failed'),lambda r:r['rows'][0].update(target_tail_force_N=20.)):
            report=self.report(); mutate(report)
            with self.assertRaises(ValueError): checked_row(report,8)
        with self.assertRaises(ValueError): checked_row(self.report(),16)
