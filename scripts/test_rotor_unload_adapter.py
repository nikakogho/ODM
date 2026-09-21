import unittest
import numpy as np
from scripts import rotor_unload_adapter as adapter,carrier_person_join as person
from scripts.test_carrier_person_join import model


class UnloadAdapterTests(unittest.TestCase):
    def test_exact_existing_law_without_state_mutation(self):
        m=model();y=person.initial(m);n=24+6*m.drive.mechanical.cells
        y[n]=-60.;y[7]=-.01;y[8]=.001;y[16]=-.02;y[17]=0.
        original=y.copy();delta=y[7]/m.drive.gear.ratio-y[8]
        direct=np.array([y[n],y[16],y[17],delta,y[n+1],y[n+2]])
        for t in (0.,.001,.01,.05,.1):
            expected=adapter.reference.controls(m.drive.gear,delta,y[n],t,direct)
            actual=adapter.command(m,y,initial_delta=delta,initial_current=y[n],elapsed=t)
            self.assertEqual(actual,expected)
        np.testing.assert_array_equal(y,original)

    def test_uses_relative_rotor_coordinates_and_rejects_bad_layout(self):
        m=model();y=person.initial(m);a=adapter.observation(m,y)
        y[3:6]=(.1,.2,.3);y[12:15]=(.2,.3,.4)
        np.testing.assert_array_equal(adapter.observation(m,y),a)
        for bad in (y[:-1],np.full(m.size,float('nan'))):
            with self.assertRaises(ValueError):adapter.observation(m,bad)


if __name__=='__main__':unittest.main()
