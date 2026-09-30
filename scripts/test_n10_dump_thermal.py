from dataclasses import replace
import json,math,unittest
import numpy as np
from scripts import n10_dump as dump,n10_thermal as thermal,test_n10_dump_join as fixture,n05_stiff_interval as stiff,variational_restart as restart
from experiments import variational_electrical as d,variational_hybrid as h


class Tests(unittest.TestCase):
    def fixture(self,fault='none',cooling=0.):
        m,s,env,fixed=fixture.Tests().fixture(fault=fault)
        p=thermal.Parameters();capacity=list(p.capacity_J_K);capacity[3]=.01
        conductance=list(p.conductance_W_K);conductance[3]=cooling
        shutdown=list(p.shutdown_K);shutdown[3]=p.ambient_K+5.
        derate=list(p.derate_K);derate[3]=p.ambient_K+3.
        p=replace(p,capacity_J_K=tuple(capacity),conductance_W_K=tuple(conductance),shutdown_K=tuple(shutdown),derate_K=tuple(derate))
        m=replace(m,thermal=p,dump=replace(m.dump,thermal_hysteresis_K=2.))
        s=replace(s,thermal_energy=(0.,)*9,thermal_export=(0.,)*9)
        return m,s,env,fixed

    def advance(self,m,s,env,fixed,dt,**kw):
        return stiff.advance(m,env,s if isinstance(s,h.State) else h.State(s),dt,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=s.drive.isolated if isinstance(s,h.State) else s.isolated,maximum_step=.00001,**kw)

    def test_analytic_heating_trip_and_actual_sink_removal(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        heat=.01*5.;bus=math.sqrt(60.**2-2*heat/c.bus_capacity)
        exact=-c.bus_capacity*c.dump_resistance*math.log(bus/60.);ends=[]
        for tol in (1e-7,1e-8):
            end,row=self.advance(m,s,env,fixed,.0005,tolerance=tol)
            self.assertEqual(row['event'],'dump_thermal_trip');self.assertAlmostEqual(end.drive.time,exact,delta=1e-9)
            self.assertTrue(end.drive.dump_state.thermal_tripped);self.assertFalse(end.drive.dump_state.active)
            self.assertAlmostEqual(end.drive.circuit[6],heat,delta=1e-8);self.assertAlmostEqual(end.drive.circuit[1],bus,delta=1e-8)
            self.assertLess(abs(row['energy_error_J']),1e-6);self.assertLess(row['thermal_partition_error_J'],1e-6)
            after,rr=self.advance(m,end,env,fixed,.001,tolerance=tol)
            self.assertTrue(rr['completed_interval']);self.assertEqual(after.drive.circuit,end.drive.circuit);ends.append(end.drive)
        np.testing.assert_allclose(ends[0].circuit,ends[1].circuit,atol=1e-7,rtol=0)
        bdf,row=self.advance(m,s,env,fixed,.0005,tolerance=1e-8,method='BDF')
        self.assertEqual(row['event'],'dump_thermal_trip');self.assertAlmostEqual(bdf.drive.time,exact,delta=1e-9)

    def test_analytic_cooldown_recovery_restart_and_retrip(self):
        m,s,env,fixed=self.fixture(cooling=1.);stored=list(s.thermal_energy);stored[3]=.05
        s=replace(s,thermal_energy=tuple(stored),dump_state=dump.State(thermal_tripped=True))
        exact=.01*math.log(5./3.)
        end,row=self.advance(m,s,env,fixed,.01,tolerance=1e-8)
        self.assertEqual(row['event'],'dump_thermal_recover');self.assertAlmostEqual(end.drive.time,exact,delta=1e-8)
        self.assertFalse(end.drive.dump_state.thermal_tripped);self.assertTrue(end.drive.dump_state.active)
        self.assertEqual(end.drive.circuit,s.circuit);self.assertAlmostEqual(end.drive.thermal_export[3],.02,delta=1e-8)
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True,dump_fault='none')]
        blob=restart.pack(m,env,end,commands,dt=1e-6,energy_reference=h.accounted(m,end))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob));self.assertEqual((mm,ee,ss),(m,env,end))
        again,rr=self.advance(mm,ss,ee,fixed,.0005,tolerance=1e-8)
        self.assertEqual(rr['event'],'dump_thermal_trip');self.assertGreater(again.drive.circuit[6],0.)
        self.assertGreater(again.drive.time,end.drive.time)

    def test_short_bypasses_thermal_control_open_stays_open(self):
        for fault in ('short','open'):
            m,s,env,fixed=self.fixture(fault=fault);stored=list(s.thermal_energy);stored[3]=.06
            s=replace(s,thermal_energy=tuple(stored))
            end,row=self.advance(m,s,env,fixed,.0002,tolerance=1e-8)
            self.assertTrue(row['completed_interval']);self.assertTrue(end.drive.dump_state.thermal_tripped)
            self.assertEqual(end.drive.dump_state.active,fault=='short')
            if fault=='short':
                self.assertGreater(end.drive.thermal_energy[3],.06);self.assertLess(end.drive.circuit[1],60.)
            else:self.assertEqual(end.drive.circuit,s.circuit)
            self.assertLess(abs(row['energy_error_J']),1e-6)

    def test_trip_then_regenerative_bus_overvoltage(self):
        m,s,env,fixed=self.fixture();v=list(s.v);v[-2]=800.;v[-1]=800./m.electrical.gear.ratio
        s=replace(s,isolated=False,bms_open=True,v=tuple(v),circuit=(-40.,79.9,50.)+(0.,)*7);ends=[]
        for tol in (1e-7,1e-8):
            end,row=self.advance(m,s,env,fixed,.001,request=-100.,tolerance=tol)
            self.assertEqual(row['event'],'dump_thermal_trip');self.assertFalse(end.drive.dump_state.active)
            after,rr=self.advance(m,end,env,fixed,.002,request=-100.,tolerance=tol)
            self.assertEqual(rr['event'],'bus_overvoltage');self.assertEqual(after.drive.circuit[1],m.electrical.gear.circuit.maximum_bus_voltage)
            self.assertEqual(after.drive.circuit[6],end.drive.circuit[6]);self.assertLess(abs(h.accounted(m,after)-d.accounted(m,s)),1e-6)
            ends.append(after.drive)
        self.assertAlmostEqual(ends[0].time,ends[1].time,delta=1e-8)
        np.testing.assert_allclose(ends[0].circuit,ends[1].circuit,atol=1e-6,rtol=0)

    def test_invalid_ownership_and_unlocalized_step(self):
        m,s,env,fixed=self.fixture();stored=list(s.thermal_energy);stored[3]=.05-1e-7
        s=replace(s,thermal_energy=tuple(stored))
        with self.assertRaisesRegex(ValueError,'Dump thermal transition'):d.step(m,s,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True)
        with self.assertRaises(ValueError):replace(m,thermal=None)
        for bad in (0.,-1.,float('nan'),True):
            with self.assertRaises(ValueError):dump.Parameters(thermal_hysteresis_K=bad)
        with self.assertRaises(ValueError):replace(m,dump=dump.Parameters(thermal_hysteresis_K=1000.))
        with self.assertRaises(ValueError):dump.select(dump.Parameters(),dump.State(thermal_tripped=True),60.,59.)


if __name__=='__main__':unittest.main()
