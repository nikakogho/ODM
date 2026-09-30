from dataclasses import replace,asdict
import json,math,unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_inverter as a,n10_dump as dump,test_n10_battery_boundaries as fixture,n05_stiff_interval as stiff,variational_restart as restart,n04_model as adapter
from experiments import variational_electrical as d,variational_hybrid as h


class Tests(unittest.TestCase):
    def fixture(self,current=0.,omega=0.,powered=False):
        m,s,env,fixed=fixture.Tests().fixture();m=replace(m,inverter=a.Parameters(),dump=dump.Parameters())
        v=list(s.v);v[-2]=omega;v[-1]=omega/m.electrical.gear.ratio
        s=replace(s,circuit=(current,50.,50.)+(0.,)*7,v=tuple(v),bms_open=True,dump_state=dump.State(),inverter_state=a.State(powered=powered))
        return m,s,env,fixed

    def test_analytic_fixed_shaft_current_extinction_both_signs(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit;p=m.inverter
        resistance=c.motor_resistance+p.resistance_ohm
        exact=c.inductance/resistance*math.log(1+resistance*5./(50.+p.forward_drop_V))
        for sign in (-1,1):
            legacy=(sign*5.,0.,0.,50.,50.)+(0.,)*8
            port,_=d.electrical.electrical_port(m.electrical,legacy,isolated=False,bms_open=True,unpowered_diode=(p.forward_drop_V,p.resistance_ohm,sign))
            def rhs(t,y):
                row=(y[0],0.,0.,50.,50.)+(0.,)*8;derivative=port(row,0.,.03,0.)[1]
                return (derivative[0],derivative[5]+derivative[6],50.*sign*y[0])
            def event(t,y):return sign*y[0]
            event.terminal=True;event.direction=-1
            sol=solve_ivp(rhs,(0.,.001),(sign*5.,0.,0.),events=event,rtol=1e-10,atol=1e-12,max_step=1e-6)
            self.assertTrue(sol.success);self.assertAlmostEqual(sol.t[-1],exact,delta=1e-10)
            self.assertAlmostEqual(sum(sol.y[1:,-1]),.5*c.inductance*25.,delta=1e-10)

    def test_gate_loss_zero_command_and_isolation_are_distinct(self):
        m,s,env,fixed=self.fixture(current=5.,omega=100.);ends=[]
        for powered,isolated in ((True,False),(False,False),(False,True)):
            start=replace(s,inverter_state=a.State(powered=powered),isolated=isolated);state=h.State(start)
            for _ in range(4):
                remaining=.0005-state.drive.time
                if remaining<=1e-15:break
                state,row=stiff.advance(m,env,state,remaining,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=isolated,tolerance=1e-8,maximum_step=.00002)
                self.assertIn(row['event'],(None,'diode_zero_current'))
            self.assertAlmostEqual(state.drive.time,.0005,delta=1e-14)
            self.assertLess(abs(h.accounted(m,state)-d.accounted(m,start)),1e-6);ends.append(state.drive)
        # The isolated snubber remains a resistive generator load: back-EMF
        # reverses the initial positive current, unlike a blocked diode bridge.
        self.assertGreater(ends[0].circuit[0],0.);self.assertEqual(ends[1].circuit[0],0.);self.assertLess(ends[2].circuit[0],0.)
        self.assertGreater(ends[1].circuit[1],50.);self.assertEqual(ends[2].circuit[1],50.)
        self.assertGreater(ends[1].circuit[4],0.);self.assertEqual(ends[1].circuit[7],0.);self.assertGreater(ends[2].circuit[7],0.)

    def test_back_emf_regeneration_both_directions_and_refinement(self):
        for sign in (-1,1):
            m,s,env,fixed=self.fixture(omega=sign*1000.);ends=[]
            for tol in (1e-7,1e-8):
                end,row=stiff.advance(m,env,h.State(s),.0002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=tol,maximum_step=.00001)
                self.assertTrue(row['completed_interval']);self.assertLess(sign*end.drive.circuit[0],0.);self.assertGreater(end.drive.circuit[1],50.)
                self.assertGreater(end.drive.circuit[4],0.);self.assertLess(abs(row['energy_error_J']),1e-6);ends.append(end.drive)
            np.testing.assert_allclose(ends[0].circuit,ends[1].circuit,atol=1e-7,rtol=0)

    def test_onset_from_zero_and_grazing_departure(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        omega=(50.+m.inverter.forward_drop_V-.02)/c.kt;v=list(s.v);v[-2]=omega;v[-1]=omega/m.electrical.gear.ratio
        s=replace(s,v=tuple(v),dump_state=dump.State(fault='short'))
        on,row=stiff.advance(m,env,h.State(s),.0002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=1e-6)
        self.assertEqual(row['event'],'diode_turn_on');self.assertEqual(on.drive.inverter_state.diode_sign,-1)
        after,row=stiff.advance(m,env,on,.0001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=1e-6)
        self.assertTrue(row['completed_interval']);self.assertLess(after.drive.circuit[0],0.)
        m,s,env,fixed=self.fixture(omega=(50.+m.inverter.forward_drop_V)/c.kt)
        s=replace(s,inverter_state=a.State(powered=False,diode_sign=-1))
        off,row=stiff.advance(m,env,h.State(s),.0002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=1e-6)
        self.assertEqual(row['event'],'diode_zero_current');self.assertEqual(off.drive.inverter_state.diode_sign,0)
        after,row=stiff.advance(m,env,off,.0001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=1e-6)
        self.assertTrue(row['completed_interval']);self.assertEqual(after.drive.circuit[0],0.)

    def test_restart_and_invalid_control_contracts(self):
        m,s,env,fixed=self.fixture(current=-5.,omega=100.)
        end,row=stiff.advance(m,env,h.State(s),1e-5,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=1e-6)
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False,dump_fault='none',inverter_powered=False)]
        blob=restart.pack(m,env,end,commands,dt=1e-6,energy_reference=h.accounted(m,end))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob));self.assertEqual((mm,ee,ss),(m,env,end))
        self.assertEqual(d.step(m,end.drive,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.),d.step(mm,ss.drive,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.))
        config=adapter.reference();config['inverter']=asdict(a.Parameters());self.assertEqual(adapter.build(config)[0].inverter,a.Parameters())
        with self.assertRaises(ValueError):a.State(powered=True,diode_sign=-1)
        with self.assertRaises(ValueError):a.Parameters(forward_drop_V=-1.)
        with self.assertRaises(ValueError):d.validate(m,replace(s,inverter_state=None))

    def test_explicit_step_cannot_skip_diode_transitions(self):
        m,s,env,fixed=self.fixture(current=.001)
        with self.assertRaisesRegex(ValueError,'Diode current reversal'):d.step(m,s,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.)
        m,s,env,fixed=self.fixture(omega=(50.+m.inverter.forward_drop_V-.0001)/m.electrical.gear.circuit.kt)
        s=replace(s,dump_state=dump.State(fault='short'))
        with self.assertRaisesRegex(ValueError,'Diode turn-on'):d.step(m,s,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.)


if __name__=='__main__':unittest.main()
