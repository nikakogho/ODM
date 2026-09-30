import copy
import json
from pathlib import Path
import unittest
import tempfile
from scripts import audit_n10_cycle_chain as a


class Tests(unittest.TestCase):
    def chain(self):
        paths=[Path('work/n10-sink-healthy-v2'),Path('work/n10-continuous-retrieve-v1')]
        return [json.loads((p/'summary.json').read_bytes()) for p in paths],[a.hashlib.sha256((p/'final.json').read_bytes()).hexdigest() for p in paths]
    def test_actual_retained_two_cycle_chain(self):
        d,h=self.chain();r=a.audit(d,h);self.assertTrue(r['passed']);self.assertEqual(len(r['cycles']),2)
        self.assertAlmostEqual(r['cycles'][1]['start_s'],4.);self.assertAlmostEqual(r['cycles'][1]['end_s'],8.)
    def test_reset_temperature_gas_clock_or_wrong_parent_rejected(self):
        for kind in ('thermal','gas','clock','parent'):
            d,h=self.chain()
            if kind=='parent':d[1]['parent_checkpoint_sha256']='wrong'
            elif kind=='clock':d[1]['prior']['drive']['time']=0.
            else:d[1]['initial']['drive']['thermal_energy' if kind=='thermal' else 'pneumatic_state'][0]=0.
            with self.subTest(kind=kind),self.assertRaises(ValueError):a.audit(d,h)
    def test_unowned_heat_and_mass_fail(self):
        for kind in ('thermal','gas'):
            d,h=self.chain();d[1]['final']['drive']['thermal_energy' if kind=='thermal' else 'pneumatic_state'][0]+=1.
            with self.subTest(kind=kind):self.assertFalse(a.audit(d,h)['passed'])
    def test_failed_mission_and_changed_energy_origin_rejected(self):
        d,h=self.chain();d[1]['passed']=False
        with self.assertRaises(ValueError):a.audit(d,h)
        d,h=self.chain();d[1]['physical_energy_reference_J']+=1.
        with self.assertRaises(ValueError):a.audit(d,h)

    def test_corrupt_final_checkpoint_is_rejected(self):
        source=Path('work/n10-sink-healthy-v2')
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);case=root/'case';case.mkdir()
            (case/'summary.json').write_bytes((source/'summary.json').read_bytes())
            cp=json.loads((source/'final.json').read_bytes());cp['runtime']['payload']['state']['drive']['time']+=1.
            (case/'final.json').write_text(json.dumps(cp),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'integrity-checked'):a.run([case],root/'output')


if __name__=='__main__':unittest.main()
