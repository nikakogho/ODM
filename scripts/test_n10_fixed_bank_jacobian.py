"""Independent full-column oracle for the scoped mass-solve optimization."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
import numpy as np
from scripts import n10_fixed_bank_jacobian as block,physical_increment_jacobian as full
from scripts import test_n10_bank_runtime as fixture_module
from experiments import variational_electrical as d,variational_ports as ports


class Tests(unittest.TestCase):
    def test_full_matrix_parity_with_active_capacity_and_thermal_fade(self):
        m,s,fixed=fixture_module.Tests().fixture()
        m=replace(m,thermal=d.thermal_law.Parameters())
        thermal=np.array(m.thermal.capacity_J_K)*40.;thermal[7]=m.thermal.capacity_J_K[7]*150.
        s=replace(s,thermal_energy=tuple(map(float,thermal)),thermal_export=(0.,)*9)
        for mode in ('free','both'):
            state=replace(s,mode=mode)
            def friction(q,v,stage):
                caps=d.capacity_limits(m,stage.thermal_energy,(120.,None),bank=stage.bank_state)
                force=np.zeros(m.mechanical.size)
                # A fixed-sign slip branch stresses actual pad-state coupling.
                for name,cap in zip(('clutch','brake'),caps):force-=ports.incidence(m.mechanical,q,name)*cap
                return force,(0.,0.)
            y,rhs,finish=d.interval(m,state,brake_capacity=None,fixed=fixed,state_friction=friction,_event_probe=True)
            z=np.zeros_like(y);steps=rhs.derivative_steps(y,1e-6)
            columns=block.mechanical_columns(m,rhs,y,fixed)
            ordinary=lambda t,z:rhs(y+z)
            cheap=lambda t,z:rhs(y+z,_rates_only=True)
            a=full.evaluate(ordinary,0.,z,y,absolute_steps=steps)
            b=block.evaluate(ordinary,cheap,0.,z,steps,columns)
            np.testing.assert_allclose(a,b,rtol=1e-12,atol=1e-9)
            self.assertLess(len(columns),len(y)/2)
            start=len(y)-m.caliper_bank.size
            for i in m.caliper_bank.active_calipers:self.assertIn(start+7+8*i,columns)
            self.assertNotIn(start+7+8*2,columns)

    def test_scoped_guard_rejects_missing_bank_free_housing_or_piston_join(self):
        m,s,fixed=fixture_module.Tests().fixture();y,rhs,_=d.interval(m,s,brake_capacity=None,fixed=fixed)
        for candidate,support in ((replace(m,caliper_bank=None),fixed),(m,()),(SimpleNamespace(caliper_bank=m.caliper_bank,pneumatic_mount=True),fixed)):
            with self.assertRaises(ValueError):block.mechanical_columns(candidate,rhs,y,support)

    def test_counts_and_invalid_inputs(self):
        calls=[0,0]
        def ordinary(t,z):calls[0]+=1;return np.array([2*z[0],3*z[1],0.])
        def cheap(t,z):calls[1]+=1;return np.array([2*z[0],0.,0.])
        a=block.evaluate(ordinary,cheap,0.,np.zeros(3),np.ones(3)*1e-6,{1})
        np.testing.assert_array_equal(a,np.diag([2.,3.,0.]));self.assertEqual(calls,[2,4])
        for steps,columns in (([0.,1.,1.],{1}),([1.,1.,1.],{4})):
            with self.assertRaises(ValueError):block.evaluate(ordinary,cheap,0.,np.zeros(3),steps,columns)


if __name__=='__main__':unittest.main()
