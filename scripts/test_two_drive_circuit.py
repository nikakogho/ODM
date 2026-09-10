from dataclasses import replace
import unittest
import numpy as np
from scripts import twin_winding as t,two_drive_circuit as d
from experiments import variational_winding as w
from simulation.src.odm_sim.r30_winding_inputs import reference


class TwoDriveTests(unittest.TestCase):
    def model(self):
        drive=d.electrical.from_inputs(reference());return d.Model(t.Model(w.Model(cells=1,dry_mass=40.,person_mass=120.,ea=100.)),(drive,drive))

    def test_shared_bus_power_balance_and_current_sum(self):
        m=self.model();s=d.initial(m);v=np.array(s.v);v[m.mechanical.indices(0)[-2]]=1.;v[m.mechanical.indices(1)[-2]]=-2.;c=np.array(s.circuit);c[:2]=(3.,-4.);c[2]=49.99
        rates,row=d.rhs(m,np.array(s.q),v,c,(-10.,20.),False,False,False)
        self.assertLess(abs(row['power_residual']),1e-9)
        shared=m.drives[0].gear.circuit
        self.assertAlmostEqual(rates[2*m.mechanical.size+2],(row['battery_current']-row['bus_draw'])/shared.bus_capacity)

    def test_asymmetric_actual_current_dynamics_conserve_energy_and_momenta(self):
        m=self.model();s=d.initial(m,stretch=1.001);energy=d.accounted(m,s)
        for _ in range(10):s=d.step(m,s,1e-5,(-10.,20.))
        self.assertLess(s.circuit[0],0.);self.assertGreater(s.circuit[1],0.);self.assertLess(s.circuit[2],50.)
        self.assertLess(abs(d.accounted(m,s)-energy),1e-7)
        row=t.evaluate(m.mechanical,np.array(s.q),np.array(s.v))
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(row[key],0.,atol=1e-9)

    def test_shared_bms_and_isolation_are_distinct(self):
        m=self.model();s=d.initial(m);c=m.drives[0].gear.circuit;values=list(s.circuit);values[2]=50.-(c.discharge_limit+1)*c.battery_resistance
        tripped=d.step(m,replace(s,circuit=tuple(values)),1e-6,(-10.,20.));self.assertTrue(tripped.bms_open);self.assertFalse(tripped.isolated)
        isolated=d.step(m,s,1e-6,(-10.,20.),isolated=True);self.assertTrue(isolated.isolated);self.assertFalse(isolated.bms_open)
        self.assertTrue(d.step(m,isolated,1e-6).isolated)

    def test_shared_pack_mismatch_is_rejected(self):
        m=self.model();drive=m.drives[1];c=replace(drive.gear.circuit,bus_capacity=drive.gear.circuit.bus_capacity*2);drive=replace(drive,gear=replace(drive.gear,circuit=c))
        with self.assertRaises(ValueError):d.Model(m.mechanical,(m.drives[0],drive))

    def test_passivity_in_all_isolation_bms_dump_combinations(self):
        m=self.model();s=d.initial(m);v=np.array(s.v);v[m.mechanical.indices(0)[-2]]=2.;v[m.mechanical.indices(1)[-2]]=-1.;values=np.array(s.circuit);values[:2]=(3.,-2.)
        for isolated in (False,True):
            for opened in (False,True):
                for dump in (False,True):
                    _,row=d.rhs(m,np.array(s.q),v,values,(-10.,20.),isolated,opened,dump)
                    self.assertLess(abs(row['power_residual']),1e-9)

    def test_timestep_refinement_of_shared_circuit(self):
        m=self.model();a=d.initial(m,stretch=1.001);b=a
        for _ in range(10):a=d.step(m,a,1e-5,(-10.,20.))
        for _ in range(20):b=d.step(m,b,5e-6,(-10.,20.))
        np.testing.assert_allclose(a.q,b.q,atol=1e-9,rtol=0.);np.testing.assert_allclose(a.v,b.v,atol=1e-7,rtol=0.);np.testing.assert_allclose(a.circuit,b.circuit,atol=1e-7,rtol=0.)


if __name__=='__main__':unittest.main()
