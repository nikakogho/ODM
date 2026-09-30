"""Regression for diode event direction with battery protection still armed."""
from dataclasses import replace
import unittest
from scripts import test_n10_inverter_join as fixtures,n05_stiff_interval as stiff
from experiments import variational_hybrid as h


class DiodeBatteryScope(unittest.TestCase):
    def test_current_extinction_with_connected_and_disconnected_battery(self):
        for opened in (True,False):
            for sign in (-1,1):
                with self.subTest(bms_open=opened,sign=sign):
                    m,s,env,fixed=fixtures.Tests().fixture(current=sign*5.)
                    s=replace(s,bms_open=opened)
                    end,row=stiff.advance(m,env,h.State(s),.0005,fixed=fixed,
                        clutch_capacity=0.,brake_capacity=0.,isolated=False,
                        tolerance=1e-8,maximum_step=1e-5)
                    self.assertEqual(row['event'],'diode_zero_current')
                    self.assertEqual(end.drive.circuit[0],0.)
                    self.assertEqual(end.drive.inverter_state.diode_sign,0)
                    self.assertLess(abs(row['energy_error_J']),1e-6)


if __name__=='__main__':unittest.main()
