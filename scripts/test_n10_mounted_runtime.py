"""Common-runtime sealed piston joins, not moving-flow qualification."""
from dataclasses import replace,asdict
import json,unittest
import numpy as np
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h,variational_environment as e,variational_ports as ports
from scripts import n10_internal_piston_port as piston,n10_pneumatic as gas,variational_restart as restart
from simulation.src.odm_sim.r30_winding_inputs import reference


class Tests(unittest.TestCase):
    def fixture(self,backend='reference'):
        mm=w.Model(cells=1,ea=100.,dry_mass=55.,dry_inertia=(3.,4.,5.))
        plant=replace(gas.Parameters(),supply_area=0.,vent_area=0.,reservoir_conductance=0.,chamber_conductance=0.)
        mount=piston.Pistons((plant.piston_mass,),((.2,0.,0.),),((0.,1.,0.),))
        m=d.Model(mm,d.electrical.from_inputs(reference()),numerical_backend=backend,pneumatic=gas.Brake(plant=plant),pneumatic_mount=mount)
        s=d.initial(m);q=np.array(s.q);q[3:6]=[.1,.2,-.1];v=np.zeros(mm.size);v[:6]=[.03,.02,-.01,.2,-.1,.1]
        p=np.array(s.pneumatic_state);p[3]*=3;p[4]=.001;p[5]=.02
        return m,replace(s,q=tuple(q),v=tuple(v),pneumatic_state=tuple(p),isolated=True)

    def test_common_rhs_and_mode_mobility_use_same_owned_mass(self):
        for backend in ('reference','compiled'):
            m,s=self.fixture(backend);n=m.mechanical.size;y,rhs,_=d.interval(m,s,brake_capacity=None)
            M,mobility,G,a,_=h.system(m,s)
            np.testing.assert_allclose(rhs(y)[n:2*n],a,rtol=1e-10,atol=1e-10)
            np.testing.assert_allclose(mobility,G.T@np.linalg.solve(M,G),rtol=1e-12,atol=1e-12)

    def test_whole_rhs_energy_directional_identity(self):
        m,s=self.fixture();y,rhs,finish=d.interval(m,s,brake_capacity=None);rate=rhs(y);eps=1e-7
        derivative=(d.accounted(m,finish(y+eps*rate,0.,check=False))-d.accounted(m,finish(y-eps*rate,0.,check=False)))/(2*eps)
        self.assertAlmostEqual(derivative,0.,delta=2e-4)

    def test_exact_restart_preserves_piston_and_next_step(self):
        m,s=self.fixture();s=d.step(m,s,1e-6,brake_capacity=None)
        env=e.Environment(m.mechanical,());commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]
        packed=restart.pack(m,env,h.State(s),commands,dt=1e-6,energy_reference=d.accounted(m,s))
        mm,ee,ss,*_=restart.unpack(json.dumps(packed));self.assertEqual((mm,ee,ss),(m,env,h.State(s)))
        self.assertEqual(d.step(m,s,1e-6,brake_capacity=None),d.step(mm,ss.drive,1e-6,brake_capacity=None))

    def test_actual_impulse_preserves_internal_momentum_and_full_energy(self):
        m,s=self.fixture();v=np.array(s.v);v[6]=.1;v[-1]=2.;s=replace(s,v=tuple(v));n=len(v)
        dM=piston.delta_mass(m.pneumatic_mount,np.array(s.q)[3:6],[s.pneumatic_state[4]])
        full=np.zeros((n+1,n+1));full[:n,:n]=w.mass(m.mechanical,np.array(s.q));idx=np.r_[np.arange(6),n];full[np.ix_(idx,idx)]+=dM
        for indices in ((0,),(1,),(0,1)):
            actual=h.project(m,h.State(s),indices);va=np.r_[actual.drive.v,actual.drive.pneumatic_state[5]];before=np.r_[v,s.pneumatic_state[5]]
            G=np.array([ports.incidence(m.mechanical,np.array(s.q),('clutch','brake')[i]) for i in indices]);C=np.c_[G,np.zeros(len(indices))]
            R=np.linalg.solve(full,C.T);expected=before-R@np.linalg.solve(C@R,C@before)
            np.testing.assert_allclose(va,expected,atol=1e-12)
            self.assertAlmostEqual((full@(va-before))[-1],0.,delta=1e-12)
            self.assertAlmostEqual(actual.projection_work,.5*(va@full@va-before@full@before),delta=1e-10)
            self.assertAlmostEqual(h.accounted(m,actual),d.accounted(m,s),delta=1e-9)

    def test_fixed_housing_limit_matches_original_pneumatic_rhs(self):
        m,s=self.fixture();s=replace(s,v=(0.,)*len(s.v));fixed=tuple(range(6));old=replace(m,pneumatic_mount=None)
        # Original plant owns axial gravity; mounted port owns it through V.
        y,rhs,_=d.interval(m,s,brake_capacity=None,fixed=fixed);z,prior,_=d.interval(old,s,brake_capacity=None,fixed=fixed)
        np.testing.assert_allclose(rhs(y),prior(z),rtol=1e-10,atol=1e-9)
        self.assertAlmostEqual(d.accounted(m,s),d.accounted(old,s),delta=1e-9)

    def test_constrained_clutch_curvature_and_reactions_share_mobility(self):
        m,s=self.fixture();v=np.array(s.v);v[6]=.001;v[-1]=v[6]/ports.radius(m.mechanical,s.q[6]);s=replace(s,v=tuple(v),mode='clutch')
        y,rhs,_=d.interval(m,s,clutch_capacity=1e9,brake_capacity=None);rate=rhs(y);n=rhs.coordinate_count
        locked=ports.Sticking(m.mechanical,np.array(s.q),v,clutch=True);P=locked.mapping(y[:n]);full=P@rate[n:2*n]
        full[-1]+=w.radius_alpha(m.mechanical)/(2*ports.radius(m.mechanical,s.q[6])**3)*v[6]**2
        M,_,G,free,target=h.system(m,s)
        np.testing.assert_allclose(M@(full-free),G[:,0]*rhs.last_reactions['clutch'],rtol=1e-10,atol=1e-8)
        self.assertAlmostEqual(float(G[:,0]@full),target[0],delta=1e-12)

    def test_unowned_or_flowing_moving_gas_rejected(self):
        m,s=self.fixture()
        with self.assertRaises(ValueError):replace(m,pneumatic=None)
        with self.assertRaises(ValueError):replace(m,pneumatic=replace(m.pneumatic,plant=replace(m.pneumatic.plant,supply_area=1e-6)))
        with self.assertRaises(ValueError):d.validate(m,replace(s,pneumatic_control=gas.Control(leakage_area=1e-6)))
        with self.assertRaises(ValueError):replace(m,pneumatic_mount=replace(m.pneumatic_mount,masses=(1.,)))


if __name__=='__main__':unittest.main()
