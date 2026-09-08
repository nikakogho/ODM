from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_switched_material as m
from simulation.tests.test_r13_switched_material import fixture


class MaterialLimiterTests(unittest.TestCase):
    def test_initial_slip_trips_without_impulse_and_stays_latched(self):
        model,state=fixture(); model=replace(model,limiter_link=1)
        state=replace(state,rotor_speeds=(32.,1.,3.))
        result=m.step(model,state,1e-6)
        self.assertTrue(result.limiter_tripped)
        self.assertEqual(result.limiter_trip_bracket,(0.,0.))
        row=m.evaluate(model,result)
        self.assertEqual(row['contact_forces'][-1],0.)
        self.assertEqual(row['modes'][-1],2)
        links=(model.dry_links[0],replace(model.dry_links[1],static_capacity=0.,kinetic_capacity=0.))
        released=m.step(replace(model,limiter_link=None,dry_links=links),state,1e-6)
        np.testing.assert_array_equal(m.base.packed(result),m.base.packed(released))
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,result))))
        self.assertEqual(restored,result)
        command=m.topology.Controls(duty=.2)
        self.assertEqual(m.step(model,result,1e-6,command),m.step(model,restored,1e-6,command))
        self.assertTrue(m.step(model,result,1e-6,command).limiter_tripped)

    def test_rising_mechanical_load_localizes_trip(self):
        model,state=fixture(); controls=m.topology.Controls(duty=.1)
        links=tuple(replace(x,static_capacity=10.,kinetic_capacity=8.) for x in model.dry_links)
        model=replace(model,dry_links=links); state=replace(state,rotor_speeds=(32.,2.,2.))
        first=abs(m.evaluate(model,state,controls)['contact_forces'][-1])
        reference=m.step(model,state,1e-6,controls)
        later=abs(m.evaluate(model,reference,controls)['contact_forces'][-1])
        self.assertGreater(later,first)
        capacity=float((first+later)/2)
        model=replace(model,dry_links=(links[0],replace(links[1],static_capacity=capacity,kinetic_capacity=.8*capacity)),limiter_link=1)
        initial=m.accounted(model,state)
        result=m.step(model,state,1e-6,controls,event_tolerance=1e-11)
        self.assertTrue(result.limiter_tripped)
        low,high=result.limiter_trip_bracket
        self.assertGreater(low,0.)
        self.assertLess(high,1e-6)
        self.assertLess(high-low,1e-11)
        self.assertLess(abs(m.accounted(model,result)-initial),1e-8)
        self.assertEqual(m.evaluate(model,result,controls)['contact_forces'][-1],0.)

    def test_invalid_latch_and_config(self):
        model,state=fixture()
        with self.assertRaises(m.EnergyError): replace(model,limiter_link=10)
        with self.assertRaises(m.EnergyError): m.validate(model,replace(state,limiter_tripped=True,limiter_trip_bracket=(0.,0.)))
        with self.assertRaises(m.EnergyError): m.validate(model,replace(state,limiter_trip_bracket=(0.,0.)))
        modes=(0,)*7
        event={'time':0.,'bracket_end':1e-7,'reason':'zero_slip','before':modes,'after':modes}
        invalid=replace(state,modes=modes,events=(event,))
        with self.assertRaises(m.EnergyError): m.base.evaluate(model,invalid)
        with self.assertRaises(m.EnergyError): m.snapshot(model,invalid)


if __name__=='__main__': unittest.main()
