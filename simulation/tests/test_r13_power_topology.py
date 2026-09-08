from dataclasses import replace
import unittest
from simulation.src.odm_sim import r13_power_topology as m
from simulation.src.odm_sim.r08_circuit import Circuit
from simulation.src.odm_sim.r13_electrical_port import State


class PowerTopologyTests(unittest.TestCase):
    def test_command_loss_power_loss_and_isolation_differ(self):
        c=Circuit(); e=State(current=2.); old=m.Branches(); off=m.Controls(control_power=False)
        self.assertEqual(m.resolve(c,e,0.,m.Controls(),old,58.).motor_mode,'pwm')
        diode=m.resolve(c,e,0.,off,old,58.)
        self.assertEqual((diode.motor_mode,diode.duty),('diode',-1.))
        self.assertEqual(m.resolve(c,replace(e,current=-2.),0.,off,old,58.).duty,1.)
        isolated=m.resolve(c,e,0.,replace(off,motor_isolated=True),old,58.)
        self.assertEqual((isolated.motor_mode,isolated.duty),('snubber',0.))

    def test_passive_diode_quadrants_and_open_guard(self):
        c=Circuit(); controls=m.Controls(control_power=False); e=State()
        self.assertEqual(m.resolve(c,e,0.,controls,m.Branches(),58.).motor_mode,'open')
        for w in (-1000.,1000.):
            branch=m.resolve(c,e,w,controls,m.Branches(),58.)
            self.assertEqual(branch.motor_mode,'diode')
            derivative=(branch.duty*e.bus-c.kt*w)/c.inductance
            self.assertLess(branch.duty*derivative,0.)
        with self.assertRaises(m.EnergyError): m.margins(c,replace(e,current=.01),0.,controls,m.Branches(motor_mode='open'),58.)

    def test_bms_latch_dump_hysteresis_and_contactor(self):
        c=Circuit(); controls=m.Controls(); old=m.Branches()
        opened=m.resolve(c,State(bus=40.),0.,controls,old,58.)
        self.assertTrue(opened.bms_open)
        self.assertTrue(m.resolve(c,State(),0.,controls,opened,58.).bms_open)
        self.assertTrue(m.resolve(c,State(bms_open=True),0.,controls,old,58.).bms_open)
        self.assertFalse(m.resolve(c,State(bus=40.),0.,replace(controls,contactor=False),old,58.).bms_open)
        dumped=m.resolve(c,State(bus=59.),0.,replace(controls,contactor=False),old,58.)
        self.assertTrue(dumped.dump)
        self.assertTrue(m.resolve(c,State(bus=58.5),0.,controls,dumped,58.).dump)
        self.assertFalse(m.resolve(c,State(bus=58.),0.,controls,dumped,58.).dump)

    def test_margins_and_boundary_application(self):
        c=Circuit(); e=State(current=2.); controls=m.Controls(control_power=False)
        branch=m.resolve(c,e,0.,controls,m.Branches(),58.)
        self.assertEqual(m.margins(c,e,0.,controls,branch,58.)['diode_zero'],2.)
        self.assertLess(m.margins(c,replace(e,current=-.1),0.,controls,branch,58.)['diode_zero'],0.)
        self.assertTrue(m.apply_boundary(branch,'bms_charge').bms_open)
        self.assertTrue(m.apply_boundary(branch,'dump_engage').dump)
        with self.assertRaises(m.EnergyError): m.apply_boundary(branch,'invented')
        with self.assertRaises(m.EnergyError): m.resolve(c,e,0.,controls,branch,59.)


if __name__=='__main__': unittest.main()
