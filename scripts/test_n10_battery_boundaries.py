from dataclasses import replace
import json,unittest,math
import numpy as np
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h,variational_environment as e
from scripts import n05_stiff_interval as stiff,variational_restart as restart
from simulation.src.odm_sim.r30_winding_inputs import reference


class Tests(unittest.TestCase):
    def fixture(self):
        m=d.Model(w.Model(cells=1,ea=100.),d.electrical.from_inputs(reference()))
        s=d.initial(m);q=list(s.q);q[-2:]=[0.,0.]
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        return m,replace(s,q=tuple(q),v=(0.,)*len(q)),e.Environment(m.mechanical,()),fixed

    def test_full_empty_events_match_passive_RC_solution_and_latch(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        for upper in (True,False):
            sign=1. if upper else -1.;boundary=c.full_voltage if upper else c.empty_voltage
            ocv=boundary-sign*1e-7;bus=ocv+sign*.05
            initial=replace(s,circuit=(0.,bus,ocv)+(0.,)*7)
            final_equilibrium=(c.bus_capacity*bus+c.chemical_capacity*ocv)/(c.bus_capacity+c.chemical_capacity)
            decay=(1/c.bus_capacity+1/c.chemical_capacity)/c.battery_resistance
            exact=-math.log((boundary-final_equilibrium)/(ocv-final_equilibrium))/decay
            outcomes=[]
            for tol in (1e-7,1e-8):
                end,row=stiff.advance(m,env,h.State(initial),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=tol,maximum_step=.0001)
                self.assertEqual(row['event'],'bms_full' if upper else 'bms_empty')
                self.assertAlmostEqual(end.drive.time,exact,delta=1e-7)
                self.assertAlmostEqual(end.drive.circuit[2],boundary,delta=2e-14)
                self.assertTrue(end.drive.bms_open)
                self.assertLess(abs(row['energy_error_J']),1e-6)
                later,after=stiff.advance(m,env,end,.002,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=tol,maximum_step=.0002)
                self.assertTrue(after['completed_interval']);self.assertEqual(later.drive.circuit[2],end.drive.circuit[2]);outcomes.append(end)
            np.testing.assert_allclose(outcomes[0].drive.circuit,outcomes[1].drive.circuit,atol=1e-7,rtol=0)

    def test_initial_boundary_allows_inward_but_blocks_outward_and_not_zero(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        for boundary,sign in ((c.full_voltage,1.),(c.empty_voltage,-1.)):
            for direction in (-1.,0.,1.):
                initial=replace(s,circuit=(0.,boundary+direction*sign*.05,boundary)+(0.,)*7)
                end,row=stiff.advance(m,env,h.State(initial),.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.0001)
                self.assertTrue(row['completed_interval']);self.assertEqual(end.drive.bms_open,direction==1.)
                if direction<0:self.assertLess(sign*(end.drive.circuit[2]-boundary),0.)
                else:self.assertEqual(end.drive.circuit[2],boundary)

    def test_latched_restart_no_energy_reset(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        initial=replace(s,circuit=(0.,c.full_voltage+.05,c.full_voltage)+(0.,)*7)
        end,row=stiff.advance(m,env,h.State(initial),.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.0001)
        self.assertTrue(end.drive.bms_open);self.assertEqual(end.drive.circuit,initial.circuit)
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False)]
        blob=restart.pack(m,env,end,commands,dt=1e-6,energy_reference=h.accounted(m,end))
        mm,ee,ss,*_=restart.unpack(json.dumps(blob));self.assertEqual((mm,ee,ss),(m,env,end))
        self.assertEqual(d.step(m,end.drive,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.),d.step(mm,ss.drive,1e-6,fixed=fixed,clutch_capacity=0.,brake_capacity=0.))

    def test_actual_rotor_regeneration_continues_into_bus_after_trip(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        for event in ('bms_full','bms_charge'):
            model=m
            if event=='bms_charge':
                gear=replace(m.electrical.gear,circuit=replace(c,charge_limit=.1))
                model=replace(m,electrical=replace(m.electrical,gear=gear))
            ocv=c.full_voltage-1e-7 if event=='bms_full' else 50.
            v=list(s.v);v[-2]=100.;v[-1]=100./m.electrical.gear.ratio
            initial=replace(s,circuit=(-5.,ocv,ocv)+(0.,)*7,v=tuple(v))
            end,row=stiff.advance(model,env,h.State(initial),.005,fixed=fixed,request=-100.,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.00005)
            self.assertEqual(row['event'],event);self.assertTrue(end.drive.bms_open)
            self.assertLess(end.drive.circuit[0],0.);self.assertGreater(end.drive.circuit[1],ocv)
            after,receipt=stiff.advance(model,env,end,.001,fixed=fixed,request=-100.,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.00005)
            self.assertTrue(receipt['completed_interval']);self.assertGreater(after.drive.circuit[1],end.drive.circuit[1])
            self.assertEqual(after.drive.circuit[2],end.drive.circuit[2])
            self.assertLess(abs(h.accounted(model,after)-h.accounted(model,h.State(initial))),1e-6)

    def test_initial_current_trips_remain_actual_current_based(self):
        m,s,env,fixed=self.fixture();c=m.electrical.gear.circuit
        for ib in (c.discharge_limit+1.,-c.charge_limit-1.):
            initial=replace(s,circuit=(0.,50.-c.battery_resistance*ib,50.)+(0.,)*7)
            end,row=stiff.advance(m,env,h.State(initial),.001,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,tolerance=1e-8,maximum_step=.0001)
            self.assertTrue(end.drive.bms_open);self.assertEqual(end.drive.circuit,initial.circuit)


if __name__=='__main__':unittest.main()
