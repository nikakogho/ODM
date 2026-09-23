import unittest
import numpy as np
from scripts import curved_receiver_candidate as candidate
from scripts.test_vertical_receiver_candidate import fixture
from scripts import receiver_initial_state as initial


class Tests(unittest.TestCase):
    def setUp(self):
        self.m,self.y,cmd=fixture();self.evaluate=candidate.evaluator()
        self.kw=dict(duty=float(cmd['duty']),caps=tuple(cmd['capacities_Nm']),**{k:cmd[k] for k in ('connected','isolated','dump')})

    def test_transverse_full_state_probes_accepted(self):
        n=self.m.base.drive.mechanical.cells
        for index in (9,21,24,24+3*n):
            y=self.y.copy();y[index]+=1e-7
            dy,row=self.evaluate(self.m,y,**self.kw)
            self.assertTrue(np.all(np.isfinite(dy)))
            self.assertEqual(row['backend'],'curved-gravity-receiver-candidate-v1')

    def test_default_unchanged(self):
        old=initial.receiver.evaluate(self.m,self.y,**self.kw)
        self.evaluate(self.m,self.y,**self.kw)
        new=initial.receiver.evaluate(self.m,self.y,**self.kw)
        np.testing.assert_array_equal(old[0],new[0])
        self.assertEqual(old[1]['accounted'],new[1]['accounted'])

    def test_coupled_momentum_and_energy_derivatives(self):
        y=self.y.copy();d=self.m.base.drive_size;y[d-9:d]=10.;y[-2:]=10.
        y[9]=.0001;y[21]=-.0001
        dy,row=self.evaluate(self.m,y,**self.kw)
        dt=1e-6
        lo=initial.receiver.evaluate(self.m,y-dt*dy,**self.kw)[1]
        hi=initial.receiver.evaluate(self.m,y+dt*dy,**self.kw)[1]
        expected=row['total_mass']*np.array(self.m.base.drive.mechanical.carrier.gravity)+row['receiver_force']
        np.testing.assert_allclose((hi['momentum']-lo['momentum'])/(2*dt),expected,atol=1e-6,rtol=0)
        # Accounted energy includes about 709 kJ of chemical energy; sub-us
        # differencing amplifies floating-point cancellation. Check a plateau.
        errors=[]
        for dt in (1e-3,5e-4,2.5e-4):
            lo=initial.receiver.evaluate(self.m,y-dt*dy,**self.kw)[1]
            hi=initial.receiver.evaluate(self.m,y+dt*dy,**self.kw)[1]
            errors.append(abs((hi['accounted']-lo['accounted'])/(2*dt)+row['numerical_energy_defect_rate']))
        self.assertLess(max(errors),1e-5)


if __name__=='__main__':unittest.main()
