import unittest
import copy
import numpy as np
from scripts import startup_preload as p,motor_hold_reference as fixture
from scripts.run_startup_preload import assess


class StartupPreloadTests(unittest.TestCase):
    def test_actual_load_guard_all_channels(self):
        good=dict(modes=(0,0),brake_reaction=0.,motor_speed=0.,body_speed=0.,payout_speed=0.,current=-100.,current_target=-100.)
        self.assertTrue(p.release_candidate(**good))
        for key,value in [('modes',(2,0)),('modes',(0,1)),('brake_reaction',1.),('brake_reaction',-1.),('motor_speed',1.),('body_speed',.005),('body_speed',-1.),('payout_speed',-.005),('current',-99.)]:
            self.assertFalse(p.release_candidate(**{**good,key:value}),key)
        for key in set(good)-{'modes'}:
            with self.assertRaises(ValueError):p.release_candidate(**{**good,key:float('nan')})

    def test_initial_jerk_feedforward_and_final_equilibrium_voltage(self):
        m,s,_,_=fixture.initial();g=m.gear;size=14+6*m.mechanical.cells;y=np.asarray(s.physical[size:size+6]).copy();y[:4]=0.;y[4:]=50.
        duty,ramp=p.controls(g,0.,-.001,0.,y)
        # Quintic position has zero initial speed/acceleration but nonzero jerk;
        # the inductive voltage feedforward therefore need not start at zero.
        jerk=g.ratio*(-.001)*60/ramp**3
        expected_start=g.circuit.inductance*g.circuit.inertia*jerk/g.circuit.kt/y[4]
        self.assertAlmostEqual(duty,expected_start,places=15)
        target=g.mesh_stiffness*(-.001)/(g.ratio*g.circuit.kt)
        y[0]=target;y[3]=-.001
        duty,_=p.controls(g,0.,-.001,ramp,y)
        expected=(g.circuit.motor_resistance+g.circuit.esc_resistance)*target/y[4]
        self.assertAlmostEqual(duty,expected,places=13)

    def test_invalid_controls_and_start_settings_rejected(self):
        m,s,_,_=fixture.initial();size=14+6*m.mechanical.cells;y=np.asarray(s.physical[size:size+6])
        for limit in (0.,True,121.,float('nan')):
            with self.assertRaises(ValueError):p.controls(m.gear,0.,-.001,0.,y,limit)
            with self.assertRaises(ValueError):p.run({},current_limit=limit)
        for scale in (0.,True,2.,float('inf')):
            with self.assertRaises(ValueError):p.run({},dt_scale=scale)

    def assessment_fixture(self):
        # Assessor injection fixture only; it is not integrated physics data.
        source={'checkpoint':{'payload':{'interval':{'payload':{'hybrid':{'payload':{'state':{'physical':[1.,2.]}}}}}}}}
        row=dict(time=.12,brake_capacity=0.,modes=(0,2),current=-100.,bus=50.,battery_current=30.,body_speed=.001,payout_speed=0.)
        result=dict(trace=[row],initial_physical=[1.,2.],ready_to_release=True,release_time=.1,max_energy_error=1e-9)
        return source,result

    def test_assessor_accepts_declared_synthetic_fixture(self):
        source,result=self.assessment_fixture()
        self.assertTrue(all(assess(result,source,True).values()))

    def test_assessor_rejects_energy_handoff_and_electrical_corruption(self):
        source,result=self.assessment_fixture()
        for key,value in [('max_energy_error',1e-5),('initial_physical',[9.,2.])]:
            broken={**result,key:value}
            self.assertFalse(all(assess(broken,source,True).values()))
        for key,value in [('current',122.),('bus',81.),('battery_current',91.),('body_speed',.006),('modes',(2,2)),('time',.119)]:
            broken=copy.deepcopy(result);broken['trace'][0][key]=value
            self.assertFalse(all(assess(broken,source,True).values()),key)

    def test_insufficient_current_assessor_requires_brake_retained(self):
        source,result=self.assessment_fixture()
        result.update(ready_to_release=False,release_time=None)
        result['trace'][0].update(brake_capacity=150.,modes=(0,0))
        self.assertTrue(all(assess(result,source,False).values()))
        result['trace'][0]['brake_capacity']=0.
        self.assertFalse(all(assess(result,source,False).values()))


if __name__=='__main__':unittest.main()
