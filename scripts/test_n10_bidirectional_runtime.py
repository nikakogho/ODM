from dataclasses import asdict,replace
import copy,json,unittest
import numpy as np
from scripts import n10_pneumatic as gas,n10_caliper_bank as bank,variational_restart as restart
from scripts import n05_stiff_interval as stiff
from scripts import n10_capacity_events as events
from scripts import test_n10_bank_runtime as fixture_module
from experiments import variational_electrical as d,variational_environment as e,variational_hybrid as h
from work import n10_bidirectional_inlet as oracle


class Tests(unittest.TestCase):
    def datum(self):
        m,s,fixed=fixture_module.Tests().fixture();p=m.caliper_bank
        p=replace(p,supply=replace(p.supply,caliper=replace(p.supply.caliper,bidirectional_supply=True)))
        m=replace(m,caliper_bank=p);g=p.supply.caliper;y=np.array(s.bank_state)
        y[2]=200000.*g.reservoir_volume/(g.gas_constant*300.);y[3]=200000.*g.reservoir_volume/(g.gamma-1)
        for i in range(p.supply.count):
            volume=g.dead_volume+g.piston_area*y[7+8*i]
            y[5+8*i]=600000.*volume/(g.gas_constant*330.);y[6+8*i]=600000.*volume/(g.gamma-1)
            y[p.air_size+3*i:p.air_size+3*i+2]=[1.,0.]
        return m,replace(s,bank_state=tuple(map(float,y))),fixed

    def test_parameterized_law_matches_separate_delta_oracle(self):
        m,s,fixed=self.datum();p=m.caliper_bank.supply.caliper;c=gas.Control(release=True)
        for chamber in bank.supply.chambers(m.caliper_bank.supply,s.bank_state[:m.caliper_bank.air_size]):
            a,ma=gas.evaluate(p,chamber,c,flow_fractions=(.4,.3))
            b,mb=oracle.evaluate(gas.evaluate,replace(p,bidirectional_supply=False),chamber,c,flow_fractions=(.4,.3))
            np.testing.assert_allclose(a,b,rtol=1e-13,atol=1e-10)
            self.assertLess(ma['supply_flow_kg_s'],0.);self.assertEqual(ma['supply_flow_kg_s'],mb['supply_flow_kg_s'])
        with self.assertRaises(ValueError):replace(p,bidirectional_supply=1)
        with self.assertRaises(ValueError):oracle.evaluate(gas.evaluate,p,chamber,c)

    def test_common_port_exact_rate_energy_and_reverse_derivative_scales(self):
        m,s,fixed=self.datum();y,rhs,finish=d.interval(m,s,brake_capacity=None,fixed=fixed);rate=rhs(y)
        expected,meta=bank.evaluate(m.caliper_bank,s.bank_state,s.bank_controls,s.circuit[1],d.bank_gravity(m,s.q))
        np.testing.assert_array_equal(rate[-m.caliper_bank.size:],expected)
        self.assertTrue(all(c['supply_flow_kg_s']<0 for c in meta['calipers']))
        eps=1e-8
        derivative=(d.accounted(m,finish(y+eps*rate,0.,check=False))-d.accounted(m,finish(y-eps*rate,0.,check=False)))/(2*eps)
        self.assertAlmostEqual(derivative,0.,delta=2e-4)
        p=m.caliper_bank.supply.caliper;z=bank.supply.chambers(m.caliper_bank.supply,s.bank_state[:m.caliper_bank.air_size])[0]
        # Challenge the derivative near a reverse-flow equality, not at a
        # 400 kPa gap where a 1 J chamber perturbation is already small enough.
        z[1]=(gas.gas(p,z)[2]-100.)*p.reservoir_volume/(p.gamma-1)
        steps=gas.derivative_steps(p,z,gas.Control(release=True),np.ones(10))
        self.assertLess(steps[1],1.);self.assertLess(steps[3],1.)

    def test_exact_restart_carries_topology_and_rejects_missing_field(self):
        m,s,fixed=self.datum();env=e.Environment(m.mechanical,());state=h.State(s,None)
        command=dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,bank_controls=[asdict(c) for c in s.bank_controls],bank_regulator_fault=s.bank_regulator_fault)
        cp=restart.pack(m,env,state,[command],dt=1e-6,energy_reference=d.accounted(m,s))
        restored=restart.unpack(restart.canonical(cp))
        self.assertEqual(restored[0],m);self.assertEqual(restored[2],state)
        broken=copy.deepcopy(cp);del broken['payload']['model']['caliper_bank']['supply']['caliper']['bidirectional_supply']
        broken['sha256']=restart.digest(broken['payload'])
        with self.assertRaises(ValueError):restart.unpack(restart.canonical(broken))

    def test_reverse_flow_short_common_transient_refinement_and_restart(self):
        m,s,fixed=self.datum();env=e.Environment(m.mechanical,());ends=[];event_histories=[]
        for tol,step in ((1e-7,.0002),(1e-8,.0001)):
            end=h.State(s);history=[];iterations=0
            while end.drive.time<.002-1e-12:
                end,row=stiff.advance(m,env,end,.002-end.drive.time,fixed=fixed,clutch_capacity=0.,brake_capacity=None,
                    isolated=True,tolerance=tol,maximum_step=step,mechanical_jacobian='fixed-bank')
                self.assertLess(abs(row['energy_error_J']),1e-6);self.assertLess(row['pneumatic_mass_error_kg'],1e-10)
                if row['event']:
                    self.assertTrue(row['event'].startswith(('brake_','clutch_')))
                    history.append((row['event'],end.drive.time))
                    end,join=events.transition(m,env,end,row['event'],caps=(0.,None),fixed=fixed,request=0.,isolated=True,bracket_s=1e-8 if tol==1e-7 else 5e-9)
                iterations+=1;self.assertLess(iterations,10)
            ends.append(end);event_histories.append(history)
        self.assertEqual([r[0] for r in event_histories[0]],[r[0] for r in event_histories[1]])
        self.assertTrue(event_histories[0])
        self.assertLess(max(abs(a[1]-b[1]) for a,b in zip(*event_histories)),1e-7)
        np.testing.assert_allclose(ends[0].drive.bank_state,ends[1].drive.bank_state,rtol=0.,atol=1e-6)
        self.assertLess(ends[1].drive.bank_state[5],s.bank_state[5])
        command=dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,bank_controls=[asdict(c) for c in s.bank_controls],bank_regulator_fault=s.bank_regulator_fault)
        cp=restart.pack(m,env,ends[1],[command],dt=1e-6,energy_reference=d.accounted(m,s))
        recovered=restart.unpack(restart.canonical(cp))[2]
        a=d.step(m,ends[1].drive,1e-6,clutch_capacity=0.,brake_capacity=None,fixed=fixed)
        b=d.step(m,recovered.drive,1e-6,clutch_capacity=0.,brake_capacity=None,fixed=fixed)
        self.assertEqual(a,b)


if __name__=='__main__':unittest.main()
