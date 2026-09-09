import copy
import unittest
from simulation.tests.test_audit_r13_monolithic_campaign import synthetic_report
from simulation.scripts.r1303_select_window import select


class WindowSelectionTests(unittest.TestCase):
    def test_selection_is_owned_and_does_not_claim_accuracy(self):
        parent=synthetic_report(); before=copy.deepcopy(parent); key=(32,.001,1e-8)
        selected=select(parent,[key]); self.assertEqual(parent,before); self.assertEqual(len(selected['rows']),1)
        self.assertEqual(len(selected['window_selection']['excluded']),7)
        self.assertIn('not an accuracy pass',selected['window_selection']['scope'])
        selected['rows'][0]['final_positions'][0][0]=99
        self.assertEqual(parent,before)

    def test_absent_duplicate_failed_and_unbound_cases_rejected(self):
        key=(32,.001,1e-8)
        for cases in ([],[key,key],[(999,.001,1e-8)]):
            with self.assertRaises(ValueError): select(synthetic_report(),cases)
        for mutation in ('failure','restart','source'):
            report=synthetic_report()
            if mutation=='failure': report['rows'][0]['failure']='timeout'
            if mutation=='restart': report['rows'][0]['restart_exact']=False
            if mutation=='source': report['sources_unchanged']=False
            with self.assertRaises(ValueError): select(report,[key])
        report=synthetic_report(); report['rows'][-1]['failure']='timeout'
        self.assertEqual(len(select(report,[key])['rows']),1)
        report=synthetic_report(); report['rows'][-1]['duration']=.003
        with self.assertRaises(ValueError): select(report,[key])
