from dataclasses import replace
import unittest
from unittest.mock import patch
import numpy as np
from scripts import n10_pneumatic as p,test_n10_pneumatic as component,test_n10_pneumatic_join as joined


class Tests(unittest.TestCase):
    def test_component_energy_release_return_and_refinement(self):
        plant=p.Parameters(flow_viscosity_Pa_s=1.85e-5);test=component.Tests()
        y=p.initial(plant);released=test.integrate(plant,y,p.Control(release=True),.15)
        self.assertGreater(released[4],0.)
        first=test.integrate(plant,released,p.Control(),1.,1e-8)
        second=test.integrate(plant,released,p.Control(),1.,1e-9)
        np.testing.assert_allclose(first,second,atol=2e-7,rtol=2e-7)
        self.assertGreater(p.evaluate(plant,first,p.Control())[1]['pad_force_N'],4000.)

    def test_parallel_branches_and_limits(self):
        plant=p.Parameters(flow_viscosity_Pa_s=1.85e-5)
        two=p.aggregate(plant,2)
        self.assertEqual(two.parallel_flow_paths,2);self.assertEqual(two.reservoir_volume,plant.reservoir_volume)
        for gap in (1e-6,.01,1e5):
            self.assertAlmostEqual(p.mass_flow(two,101325.+gap,298.15,101325.,two.vent_area)/p.mass_flow(plant,101325.+gap,298.15,101325.,plant.vent_area),2.,delta=1e-13)
        for kwargs in ({'flow_viscosity_Pa_s':-1.},{'restriction_length_m':-1.},{'discharge_coefficient':1.1},{'parallel_flow_paths':1.5}):
            with self.assertRaises(ValueError):p.Parameters(**kwargs)

    def test_actual_shared_state_roundtrip_and_motion(self):
        old=joined.Tests.fixture
        def fixture(test):
            m,s,fixed=old(test);m=replace(m,pneumatic=replace(m.pneumatic,plant=replace(m.pneumatic.plant,flow_viscosity_Pa_s=1.85e-5)))
            return m,s,fixed
        with patch.object(joined.Tests,'fixture',fixture):
            test=joined.Tests();test.test_state_map_mass_energy_and_restart();test.test_pressure_release_changes_actual_hold()


if __name__=='__main__':unittest.main()
