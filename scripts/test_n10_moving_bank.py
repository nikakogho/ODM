"""Shared sealed bank mechanics, with independent full-mass comparisons."""
from dataclasses import replace,asdict
import json,unittest
import numpy as np
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h,variational_environment as e,variational_ports as ports
from scripts import n10_caliper_bank as bank,n10_internal_piston_port as piston,variational_restart as restart,n10_service_actuation as act
from simulation.src.odm_sim.r30_winding_inputs import reference


class Tests(unittest.TestCase):
    def fixture(self,k=4,backend='reference'):
        mm=w.Model(cells=1,ea=100.,dry_mass=55.,dry_inertia=(3.,4.,5.))
        p=bank.Parameters();g=replace(p.supply.caliper,supply_area=0.,vent_area=0.,chamber_conductance=0.)
        offsets=((.2,0.,0.),(-.2,.1,0.),(0.,0.,.2),(.1,-.1,0.))[:k];axes=((0.,1.,0.),(0.,0.,1.),(1.,0.,0.),(0.,-1.,0.))[:k]
        p=replace(p,supply=replace(p.supply,caliper=g,regulator_area=0.,count=k),active_calipers=tuple(range(min(k,2))),piston_axes_local=axes)
        mount=piston.Pistons((g.piston_mass,)*k,offsets,axes)
        m=d.Model(mm,d.electrical.from_inputs(reference()),numerical_backend=backend,caliper_bank=p,pneumatic_mount=mount)
        s=d.initial(m);q=np.array(s.q);q[3:6]=[.1,.2,-.1];v=np.zeros(mm.size);v[:6]=[.03,.02,-.01,.2,-.1,.1];y=np.array(s.bank_state)
        for i in range(k):y[6+8*i]*=2.+i/2;y[7+8*i]=.0008+i*.0002;y[8+8*i]=.02-i*.01
        return m,replace(s,q=tuple(q),v=tuple(v),bank_state=tuple(y),isolated=True)

    def test_owned_mass_matches_full_independent_solve_and_mode_mobility(self):
        for k in (1,2,4):
            m,s=self.fixture(k);q=np.array(s.q);v=np.array(s.v);n=len(q);owned,rates=d.piston_dynamics.state_and_rates(m,s)
            x,pv,idx=d.piston_dynamics.coordinates(m,owned);base=w.evaluate(m.mechanical,q,v,np.zeros(n))
            full,F,_=piston.augment(m.pneumatic_mount,base['mass'],base['mass']@base['acceleration'],q,v,x,pv,np.array(m.pneumatic_mount.masses)*rates[idx],m.mechanical.gravity)
            expected=np.linalg.solve(full,F);y,rhs,_=d.interval(m,s,brake_capacity=None);actual=rhs(y)
            np.testing.assert_allclose(actual[n:2*n],expected[:n],rtol=1e-10,atol=1e-10)
            np.testing.assert_allclose(actual[-m.caliper_bank.size:][idx],expected[n:],rtol=1e-10,atol=1e-8)
            M,B,G,a,_=h.system(m,s);np.testing.assert_allclose(a,expected[:n],rtol=1e-10,atol=1e-10)
            np.testing.assert_allclose(B,G.T@np.linalg.solve(M,G),rtol=1e-12,atol=1e-12)

    def test_shared_energy_directional_identity(self):
        for k in (1,2,4):
            m,s=self.fixture(k);y,rhs,finish=d.interval(m,s,brake_capacity=None);rate=rhs(y);eps=1e-7
            derivative=(d.accounted(m,finish(y+eps*rate,0.,check=False))-d.accounted(m,finish(y-eps*rate,0.,check=False)))/(2*eps)
            self.assertAlmostEqual(derivative,0.,delta=2e-4)

    def test_fixed_housing_limit_and_compiled_parity(self):
        m,s=self.fixture();s=replace(s,v=(0.,)*len(s.v));fixed=tuple(range(6));old=replace(m,pneumatic_mount=None)
        y,rhs,_=d.interval(m,s,brake_capacity=None,fixed=fixed);z,other,_=d.interval(old,s,brake_capacity=None,fixed=fixed)
        np.testing.assert_allclose(rhs(y),other(z),rtol=1e-10,atol=1e-9);self.assertAlmostEqual(d.accounted(m,s),d.accounted(old,s),delta=1e-9)
        m,s=self.fixture();cm=replace(m,numerical_backend='compiled');y,rhs,_=d.interval(m,s,brake_capacity=None);z,other,_=d.interval(cm,s,brake_capacity=None)
        np.testing.assert_allclose(rhs(y),other(z),rtol=1e-10,atol=1e-8)

    def test_actual_impulse_retains_each_internal_momentum(self):
        m,s=self.fixture();v=np.array(s.v);v[6]=.1;v[-1]=2.;s=replace(s,v=tuple(v));n=len(v)
        owned,rates=d.piston_dynamics.state_and_rates(m,s);_,full,_=d.piston_dynamics.reduced(m,np.array(s.q),v,np.zeros(n),owned,rates);_,pv,idx=d.piston_dynamics.coordinates(m,owned);before=np.r_[v,pv]
        for indices in ((0,),(1,),(0,1)):
            actual=h.project(m,h.State(s),indices);after=np.r_[actual.drive.v,np.asarray(actual.drive.bank_state)[idx]]
            G=np.array([ports.incidence(m.mechanical,np.array(s.q),('clutch','brake')[i]) for i in indices]);C=np.c_[G,np.zeros((len(indices),len(pv)))];R=np.linalg.solve(full,C.T);expected=before-R@np.linalg.solve(C@R,C@before)
            np.testing.assert_allclose(after,expected,atol=1e-12);np.testing.assert_allclose((full@(after-before))[n:],0.,atol=1e-12)
            self.assertAlmostEqual(actual.projection_work,.5*(after@full@after-before@full@before),delta=1e-10)
            self.assertAlmostEqual(h.accounted(m,actual),d.accounted(m,s),delta=1e-9)

    def test_exact_restart_and_actual_next_step(self):
        m,s=self.fixture();env=e.Environment(m.mechanical,());s=d.step(m,s,1e-6,brake_capacity=None)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,**act.commands(m,s))]
        packet=restart.pack(m,env,h.State(s),schedule,dt=1e-6,energy_reference=d.accounted(m,s));mm,ee,ss,*_=restart.unpack(json.dumps(packet))
        self.assertEqual((mm,ee,ss),(m,env,h.State(s)));self.assertEqual(d.step(m,s,1e-6,brake_capacity=None),d.step(mm,ss.drive,1e-6,brake_capacity=None))

    def test_flow_leakage_and_mismatched_owners_rejected(self):
        m,s=self.fixture();p=m.caliper_bank
        for bad in (replace(p,supply=replace(p.supply,regulator_area=1e-6)),replace(p,supply=replace(p.supply,caliper=replace(p.supply.caliper,vent_area=1e-6))),replace(p,relief=bank.relief_port.Parameters())):
            with self.assertRaises(ValueError):replace(m,caliper_bank=bad)
        controls=list(s.bank_controls);controls[2]=replace(controls[2],leakage_area=1e-6)
        with self.assertRaises(ValueError):d.validate(m,replace(s,bank_controls=tuple(controls)))
        with self.assertRaises(ValueError):replace(m,pneumatic_mount=replace(m.pneumatic_mount,masses=(.5,)*4))
        with self.assertRaises(ValueError):d.interval(replace(m,pneumatic_mount=None),s,brake_capacity=None)


if __name__=='__main__':unittest.main()
