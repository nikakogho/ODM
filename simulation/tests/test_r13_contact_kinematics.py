from dataclasses import replace
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from simulation.src.odm_sim import r13_coulomb_traction as c,r13_powered_material as m
from simulation.tests.r13_stiff_fixture import fixture
from simulation.tests.test_r13_material_thermal import compiled_fixture


class ContactKinematicsTests(unittest.TestCase):
    def test_common_force_assembly_occurs_once_and_matches_frozen_candidate(self):
        raw=json.loads((Path(__file__).resolve().parents[1]/'results/r13d-contact-assembly-candidate/summary.json').read_text())
        for row in raw['rows']:
            model,state=fixture(row['cells']); original=c.sliding.chain.evaluate
            with patch.object(c.sliding.chain,'evaluate',wraps=original) as tracked:
                actual=m.evaluate(model,state)
            self.assertEqual(tracked.call_count,1)
            np.testing.assert_array_equal(actual['acceleration'],row['baseline_acceleration'])

    def test_extracted_maps_exact_and_do_not_evaluate_force_balance(self):
        for cells in (1,2,4):
            model,state=fixture(cells); local,ls,_,_=m.mechanical.world.local_view(model.material,state.material)
            old=c.system(local,ls,model.contact)
            with patch.object(c.sliding.chain,'evaluate',side_effect=AssertionError('unneeded force solve')):
                new=c.kinematics(local,ls,model.contact)
            for key in new: np.testing.assert_array_equal(new[key],old[key])

    def test_default_powered_frozen_trajectory_remains_exact(self):
        from simulation.src.odm_sim import r13_switched_material as switched
        data=json.loads((Path(__file__).resolve().parents[1]/'results/r13d-adaptive-comparison/summary.json').read_text())
        model,state=compiled_fixture(); model=replace(model,compensate_battery_updates=True)
        for _ in range(40): state=switched.step(model,state,.5e-6,switched.topology.Controls(duty=.1),event_tolerance=1e-12)
        np.testing.assert_array_equal(m.packed(state),data['rows'][0]['final'])


if __name__=='__main__': unittest.main()
