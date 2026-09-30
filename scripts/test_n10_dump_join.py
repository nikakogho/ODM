from dataclasses import replace,asdict
import json,math,unittest
import numpy as np
from scripts import n10_dump as a,test_n10_battery_boundaries as fixture,n05_stiff_interval as stiff,variational_restart as restart,n04_model as adapter
from experiments import variational_electrical as d,variational_hybrid as h


class Tests(unittest.TestCase):
    def fixture(self,bus=60.,fault='none'):
        m,s,env,fixed=fixture.Tests().fixture();m=replace(m,dump=a.Parameters())
        s=replace(s,circuit=(0.,bus,50.)+(0.,)*7,isolated=True,dump_state=a.State(fault=fault))
        return m,s,env,fixed

    def test_independent_RC_switch_off_and_no_zero_time_chatter(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        exact=c.bus_capacity*c.dump_resistance*math.log(60./m.dump.off_voltage_V)
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=tol,maximum_step=.0001)
            self.assertEqual(row['event'],'dump_off');self.assertAlmostEqual(end.drive.time,exact,delta=1e-8)
            self.assertFalse(end.drive.dump_state.active)
            self.assertAlmostEqual(end.drive.circuit[6],.5*c.bus_capacity*(60.**2-m.dump.off_voltage_V**2),delta=1e-7)
            later,receipt=stiff.advance(m,env,end,.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=tol,maximum_step=.0001)
            self.assertTrue(receipt['completed_interval']);self.assertEqual(later.drive.circuit,end.drive.circuit)

    def test_open_and_shorted_switch_retain_physical_resistor_energy(self):
        for fault in ('open','short'):
            m,s,env,fixed=self.fixture(fault=fault);c=m.electrical.gear.circuit
            end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,tolerance=1e-8,maximum_step=.0001)
            self.assertTrue(row['completed_interval'])
            expected=60. if fault=='open' else 60.*math.exp(-.002/(c.dump_resistance*c.bus_capacity))
            self.assertAlmostEqual(end.drive.circuit[1],expected,delta=1e-8)
            self.assertAlmostEqual(end.drive.circuit[6],.5*c.bus_capacity*(60.**2-expected**2),delta=1e-7)
            self.assertLess(abs(row['energy_error_J']),1e-6)

    def test_regeneration_switches_on_then_off_without_reset(self):
        m,s,env,fixed=self.fixture(bus=58.99);v=list(s.v);v[-2]=100.;v[-1]=100./m.electrical.gear.ratio
        s=replace(s,isolated=False,bms_open=True,v=tuple(v),circuit=(-5.,58.99,50.)+(0.,)*7)
        on,row=stiff.advance(m,env,h.State(s),.003,fixed=fixed,request=-100.,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.00005)
        self.assertEqual(row['event'],'dump_on');self.assertTrue(on.drive.dump_state.active);self.assertLess(on.drive.circuit[0],0.)
        off,row=stiff.advance(m,env,on,.003,fixed=fixed,request=-100.,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.00005)
        self.assertEqual(row['event'],'dump_off');self.assertFalse(off.drive.dump_state.active);self.assertGreater(off.drive.time,on.drive.time+1e-6)
        self.assertLess(abs(h.accounted(m,off)-h.accounted(m,h.State(s))),1e-6)

    def test_open_dump_localizes_upper_voltage_and_rejects_continuation(self):
        m,s,env,fixed=self.fixture(bus=79.9,fault='open');v=list(s.v);v[-2]=800.;v[-1]=800./m.electrical.gear.ratio
        s=replace(s,isolated=False,bms_open=True,v=tuple(v),circuit=(-40.,79.9,50.)+(0.,)*7);ends=[]
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,env,h.State(s),.001,fixed=fixed,request=-100.,clutch_capacity=0.,brake_capacity=0.,tolerance=tol,maximum_step=.00001)
            self.assertEqual(row['event'],'bus_overvoltage');self.assertEqual(end.drive.circuit[1],m.electrical.gear.circuit.maximum_bus_voltage)
            self.assertGreater(end.drive.time,0.);self.assertLess(end.drive.time,.001);self.assertLess(end.drive.circuit[0],0.)
            self.assertEqual(end.drive.circuit[6],0.);self.assertLess(abs(row['energy_error_J']),1e-6);ends.append(end)
            commands=[dict(time=0.,request=-100.,clutch_capacity=0.,brake_capacity=0.,isolated=False,dump_fault='open')]
            packed=restart.pack(m,env,end,commands,dt=1e-6,energy_reference=h.accounted(m,end))
            self.assertEqual(restart.unpack(json.dumps(packed))[2],end)
            with self.assertRaisesRegex(ValueError,'Cannot advance'):stiff.advance(m,env,end,.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.)
        self.assertAlmostEqual(ends[0].drive.time,ends[1].drive.time,delta=1e-7)
        np.testing.assert_allclose(ends[0].drive.circuit,ends[1].drive.circuit,atol=1e-6,rtol=0)

    def test_restart_configuration_and_bad_hysteresis(self):
        m,s,env,fixed=self.fixture(fault='short');end,row=stiff.advance(m,env,h.State(s),.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True)
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True,dump_fault='short')]
        blob=restart.pack(m,env,end,commands,dt=1e-6,energy_reference=h.accounted(m,end))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob));self.assertEqual((mm,ee,ss),(m,env,end))
        self.assertEqual(d.step(m,end.drive,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.),d.step(mm,ss.drive,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.))
        c=adapter.reference();c['dump']=asdict(a.Parameters());self.assertEqual(adapter.build(c)[0].dump,a.Parameters())
        with self.assertRaises(ValueError):replace(m,dump=a.Parameters(off_voltage_V=60.))
        with self.assertRaises(ValueError):a.State(fault='unknown')


if __name__=='__main__':unittest.main()
