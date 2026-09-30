from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import run_n10_pi_loss_bounds as a


class Tests(unittest.TestCase):
    def test_only_physical_loss_fraction_changes(self):
        old=a.cycle.source.fixture('healthy')
        for fraction in (0.,.12):
            m,e,s,f,w=a.fixture(a.cycle.source.fixture,fraction)
            self.assertEqual((e,s,f,w),old[1:]);self.assertEqual(m.drive_loss.gear_load_fraction,fraction)
            self.assertEqual(replace(m,drive_loss=old[0].drive_loss),old[0])
            self.assertEqual(replace(m.drive_loss,gear_load_fraction=.06),old[0].drive_loss)
    def test_overrides_restored_on_failure(self):
        original=a.cycle.source.fixture;sources=a.cycle.source.sources
        def fail(*args,**kwargs):
            self.assertEqual(kwargs['controller'],'integral')
            self.assertIn(str(Path(a.__file__)),a.cycle.source.sources())
            with self.assertRaises(ValueError):a.run(Path('unused'),.12)
            raise RuntimeError('test')
        with patch.object(a.cycle,'run',fail):
            with self.assertRaisesRegex(RuntimeError,'test'):a.run(Path('unused'),.12)
        self.assertIs(a.cycle.source.fixture,original);self.assertIs(a.cycle.source.sources,sources);self.assertFalse(a._active)


if __name__=='__main__':unittest.main()
