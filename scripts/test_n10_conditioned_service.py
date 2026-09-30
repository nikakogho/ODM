import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import run_n10_conditioned_service as a,compare_n10_conditioned_service as comparison,run_n10_conditioned_campaign as campaign


class Tests(unittest.TestCase):
    def test_loss_mismatch_changes_no_physical_plant(self):
        base=a.service.fixture('healthy')
        for name in ('loss_uncompensated','loss_double_estimate'):
            data,check=a.fixture(name,a.service.fixture)
            self.assertEqual(data,base);self.assertTrue(check['admissible_initial_brake_hold'])

    def test_hot_and_worn_states_reinitialized_not_midrun_mutated(self):
        for name in a.VARIANTS:
            data,check=a.fixture(name,a.service.fixture)
            self.assertEqual(data[2].drive.time,0.)
            expected=name not in ('worn_7_6mm','hot_fifth_capacity')
            self.assertEqual(check['admissible_initial_brake_hold'],expected)
            self.assertEqual(check['initial_thermal_offset_J']>0,name.startswith('hot_'))
            self.assertEqual(data[2].drive.mode,'both' if expected else 'clutch')

    def test_wrapper_restores_driver_on_failure_and_rejects_nesting(self):
        original=a.service.fixture;source=a.service.sources;force=a.service.timing.Schedule.force
        with tempfile.TemporaryDirectory() as root,patch.object(a.service,'run',side_effect=RuntimeError('deliberate')):
            with self.assertRaises(RuntimeError):a.run(Path(root)/'case',variant='worn_6mm')
        self.assertIs(a.service.fixture,original);self.assertIs(a.service.sources,source);self.assertIs(a.service.timing.Schedule.force,force)
        with patch.object(a,'_active',True),tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):a.run(Path(root)/'case',variant='worn_6mm')

    def test_inadmissible_initial_state_never_claims_inhibited_safe_mission(self):
        with tempfile.TemporaryDirectory() as root,patch.object(a.service,'run') as mission:
            r=a.run(Path(root)/'case',variant='worn_7_6mm')
            self.assertFalse(r['passed']);self.assertFalse(r['mission_run']);self.assertFalse(r['hardware_safe'])
            self.assertEqual(r['outcome'],'no_admissible_initial_brake_hold');mission.assert_not_called()

    def test_mismatched_controller_cannot_compare_even_if_plant_same(self):
        with tempfile.TemporaryDirectory() as root,patch.object(comparison.common,'run') as compare:
            root=Path(root);paths=[root/'normal',root/'refined']
            for path,name in zip(paths,('loss_uncompensated','loss_double_estimate')):
                path.write_text(json.dumps(dict(mission_run=True,variant=name,initial_check={'admissible_initial_brake_hold':True})))
            with self.assertRaises(ValueError):comparison.run(*paths,root/'result')
            compare.assert_not_called()

    def test_campaign_stops_first_failed_physical_mission(self):
        calls=[]
        def run(output,**kwargs):
            calls.append(kwargs)
            if kwargs.get('initial_only'):return dict(initial_check=dict(admissible_initial_brake_hold=True))
            return dict(passed=False,mission_run=True,elapsed_s=1.)
        with tempfile.TemporaryDirectory() as root,patch.object(campaign.service,'run',run),patch.object(campaign.comparison,'run') as compare:
            r=campaign.run(Path(root)/'out')
        self.assertFalse(r['passed']);self.assertEqual(len(calls),7);compare.assert_not_called()


if __name__=='__main__':unittest.main()
