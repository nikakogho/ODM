from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import run_n10_single_sink_channel as a


class Tests(unittest.TestCase):
    def test_only_declared_resistance_and_thermal_allocation_change(self):
        old=a.service.fixture('full_battery');new=a.fixture(a.service.fixture)
        m,e,s,f,w=old;n,ee,ss,ff,ww=new
        self.assertEqual((e,s,f,w),(ee,ss,ff,ww));self.assertEqual(n.electrical.gear.circuit.dump_resistance,4.)
        corrected=replace(n,electrical=m.electrical,thermal=m.thermal);self.assertEqual(corrected,m)
        self.assertEqual(replace(n.electrical,gear=m.electrical.gear),m.electrical)
        self.assertEqual(replace(n.electrical.gear,circuit=m.electrical.gear.circuit),m.electrical.gear)
        self.assertEqual(replace(n.electrical.gear.circuit,dump_resistance=2.),m.electrical.gear.circuit)
        self.assertEqual(n.thermal.capacity_J_K[3],75.);self.assertEqual(n.thermal.conductance_W_K[3],2.)
        self.assertEqual(replace(n.thermal,capacity_J_K=m.thermal.capacity_J_K,conductance_W_K=m.thermal.conductance_W_K),m.thermal)
    def test_restore_override_on_failure_and_no_nesting(self):
        original=a.service.fixture;sources=a.service.sources
        def failing(*args,**kw):
            self.assertIsNot(a.service.fixture,original)
            self.assertIn(str(Path(a.__file__)),a.service.sources())
            with self.assertRaises(ValueError):a.run(Path('unused'))
            with self.assertRaises(ValueError):a.service.fixture('healthy')
            raise RuntimeError('test')
        with patch.object(a.service,'run',failing):
            with self.assertRaisesRegex(RuntimeError,'test'):a.run(Path('unused'))
        self.assertIs(a.service.fixture,original);self.assertIs(a.service.sources,sources);self.assertFalse(a._active)


if __name__=='__main__':unittest.main()
