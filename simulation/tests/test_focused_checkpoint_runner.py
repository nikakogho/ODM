import io
import unittest
from simulation.scripts import run_focused_checkpoint as m


class RunnerTests(unittest.TestCase):
    def test_nested_ids_and_exact_execution(self):
        class Example(unittest.TestCase):
            def test_one(self): self.assertTrue(True)
            def test_two(self): self.assertEqual(1,1)
        suite=unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromTestCase(Example),))
        expected=m.test_ids(suite)
        result=unittest.TextTestRunner(stream=io.StringIO(),resultclass=m.TrackingResult).run(suite)
        self.assertEqual(expected,result.executed_ids)
        self.assertEqual(len(expected),2)

    def test_manifest_covers_test_fixtures_and_scenarios(self):
        paths=[x.replace('\\','/') for x in m.sources()]
        for name in ('tests/test_r13_powered_material.py','src/odm_sim/r13_powered_material.py','scenarios/stage_08a_multibody_3d.json','scripts/r13_rotating_implicit_step.py','scripts/r13_rotating_implicit_values.py','scripts/run_regression.py'):
            self.assertIn(name,paths)


if __name__=='__main__': unittest.main()
