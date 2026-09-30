from dataclasses import replace
from pathlib import Path
import unittest
import numpy as np
from scripts import n10_worn_brake as worn,n10_pneumatic as p,disc_caliper_screen as cat,test_n10_pneumatic_join as fixture,test_n10_thermal_feedback as loads,n05_stiff_interval as stiff
from experiments import variational_electrical as d,variational_hybrid as h


class Load(loads.Load):
    def __call__(self,q,v):
        force,heat=super().__call__(q,v);return 10*force,heat
    def potential(self,q):return 10*super().potential(q)


class Tests(unittest.TestCase):
    def setUp(self):self.spec,self.doc=cat.parse(Path('simulation/configs/pfs47-catalogue-screen.json').read_bytes())
    def brake(self,wear,count=2,mu=.35):return worn.reference(self.spec,p.Parameters(),wear_m=wear,friction_coefficient=mu,braking_radius_m=.079502,count=count)

    def test_every_node_and_midpoint_reproduces_physical_equilibrium(self):
        widths=self.spec.total_pad_wear_m
        for wear in (*widths,*[(a+b)/2 for a,b in zip(widths,widths[1:])]):
            for count in (1,2,4):
                brake,row=self.brake(wear,count);state=p.initial(brake.plant)
                dy,actual=p.evaluate(brake.plant,state,p.Control(exhaust_blocked=True))
                np.testing.assert_allclose(dy,0.,atol=1e-9,rtol=0)
                self.assertAlmostEqual(actual['pad_force_N'],count*row['normal_force_per_caliper_N'],delta=1e-9)
                self.assertEqual(brake.plant.reservoir_volume,p.Parameters().reservoir_volume)
                expected=cat.assess(self.spec,disc_diameter_m=.2032,total_pad_wear_m=wear,friction_coefficient=.35,required_torque_Nm=1.,count=count)
                self.assertAlmostEqual(row['nominal_torque_Nm'],expected['nominal_torque_Nm'],delta=1e-10)

    def test_wear_changes_actual_hold_and_slip_at_two_tolerances(self):
        m,_,fixed=fixture.Tests().fixture();load=Load(m.mechanical.size)
        outcomes=[]
        # Same 1000 N conjugate load; new pads hold, partially and fully worn
        # cases move, with real frictional heat only in the partial-wear case.
        for wear in (0.,.0085,self.spec.total_pad_wear_m[-1]):
            mm=replace(m,pneumatic=self.brake(wear)[0]);s=replace(d.initial(mm),isolated=True)
            ends=[]
            for tol in (1e-7,1e-8):
                end,row=stiff.advance(mm,load,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tol,maximum_step=.0001)
                self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6)
                self.assertLess(row['pneumatic_mass_error_kg'],1e-10);ends.append(end)
            np.testing.assert_allclose(ends[0].drive.q,ends[1].drive.q,atol=1e-7,rtol=0)
            np.testing.assert_allclose(ends[0].drive.v,ends[1].drive.v,atol=1e-6,rtol=0)
            outcomes.append((s,ends[1]))
        self.assertEqual(outcomes[0][1].drive.q[6],outcomes[0][0].q[6])
        self.assertGreater(outcomes[1][1].drive.q[6]-outcomes[1][0].q[6],1e-6)
        self.assertGreater(outcomes[1][1].drive.brake_heat,0.)
        self.assertEqual(outcomes[2][1].modes[1],2);self.assertEqual(outcomes[2][1].drive.brake_heat,0.)
        self.assertGreater(outcomes[2][1].drive.q[6],outcomes[1][1].drive.q[6])

    def test_invalid_wear_geometry_and_no_dynamic_parameter_reset(self):
        for wear in (-.001,.01,float('nan'),True):
            with self.assertRaises(ValueError):self.brake(wear)
        for count in (0,5,True):
            with self.assertRaises(ValueError):self.brake(0.,count)
        with self.assertRaises(ValueError):worn.reference(self.spec,replace(p.Parameters(),piston_gravity=9.81),wear_m=0.,friction_coefficient=.35,braking_radius_m=.08)
        for key in ('spring_preload','spring_stiffness'):
            with self.assertRaises(ValueError):p.Parameters(**{key:-1.})
        brake,row=self.brake(self.spec.total_pad_wear_m[-1])
        self.assertEqual(brake.plant.spring_preload,0.);self.assertEqual(brake.plant.spring_stiffness,0.)
        self.assertEqual(p.evaluate(brake.plant,p.initial(brake.plant),p.Control())[1]['pad_force_N'],0.)


if __name__=='__main__':unittest.main()
