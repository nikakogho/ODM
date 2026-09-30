from dataclasses import replace,asdict
import json,unittest
import numpy as np
from scripts import n10_mesh as mesh,n05_stiff_interval as stiff,n04_model as adapter,variational_restart as restart
from scripts import test_n10_runtime as runtime_fixture
from experiments import variational_electrical as d,variational_hybrid as h,variational_environment as e


class Tests(unittest.TestCase):
    def fixture(self):
        m,s=runtime_fixture.Tests().fixture()
        return replace(m,mesh_contact=mesh.Parameters()),s

    def test_both_flanks_passivity_and_energy_gradient(self):
        m,s=self.fixture();g=m.electrical.gear;p=m.mesh_contact
        for delta in (-.1,-.002,0.,.002,.1):
            for rate in (-100.,-1.,0.,1.,100.):
                row=mesh.evaluate(p,g,delta,rate)
                self.assertGreaterEqual(row['loss'],0.)
                if abs(delta)<=.001:self.assertEqual(row,dict(torque=0.,energy=0.,loss=0.))
                else:
                    self.assertGreaterEqual(row['torque']*delta,0.)
                    eps=1e-7
                    grad=(mesh.evaluate(p,g,delta+eps,0.)['energy']-mesh.evaluate(p,g,delta-eps,0.)['energy'])/(2*eps)
                    self.assertAlmostEqual(row['torque']*rate,grad*rate+row['loss'],delta=2e-6)

    def test_zero_gap_elastic_limit_not_bilateral_damping_claim(self):
        m,s=self.fixture();g=replace(m.electrical.gear,mesh_damping=0.)
        for delta in (-.1,0.,.1):
            for rate in (-10.,10.):
                old=mesh.evaluate(None,g,delta,rate);new=mesh.evaluate(mesh.Parameters(0.),g,delta,rate)
                for key in old:self.assertAlmostEqual(old[key],new[key],places=14)

    def test_same_mesh_force_heat_and_loss_everywhere(self):
        m,s=self.fixture();n=m.mechanical.size
        for delta in (-.005,0.,.005):
            q=np.array(s.q);q[-2]=0.;q[-1]=-delta
            state=replace(s,q=tuple(q));y,rhs,_=d.interval(m,state,isolated=True)
            rates=rhs(y);contact=d.mesh_port(m,q,np.array(s.v))
            np.testing.assert_allclose(rates[n:2*n],h.system(m,state)[3],atol=1e-10,rtol=1e-12)
            self.assertEqual(rates[2*n+8],contact['loss'])
            if not delta:self.assertEqual(rates[-2],0.)

    def test_engagement_both_directions_refinement(self):
        m,s=self.fixture();mm=m.mechanical;env=e.Environment(mm,())
        fixed=tuple(i for i in range(mm.size-2) if i!=6)
        for sign in (-1.,1.):
            q=np.array(s.q);q[-2:]=0.;v=np.zeros(mm.size);v[-2]=sign*32.
            start=h.State(replace(s,q=tuple(q),v=tuple(v)))
            ends=[]
            for tol in (1e-7,1e-8):
                end,row=stiff.advance(m,env,start,.01,fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,tolerance=tol,maximum_step=.0001)
                self.assertTrue(row['completed_interval'])
                self.assertLess(abs(row['energy_error_J']),1e-6)
                self.assertGreater(end.drive.circuit[8],0.)
                self.assertGreater(sign*end.drive.v[-1],0.)
                ends.append(end.drive)
            np.testing.assert_allclose(ends[0].q,ends[1].q,atol=1e-7,rtol=0)
            np.testing.assert_allclose(ends[0].v,ends[1].v,atol=1e-5,rtol=0)

    def test_restart_and_config(self):
        m,s=self.fixture();env=e.Environment(m.mechanical,())
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        blob=restart.pack(m,env,h.State(s),schedule,dt=1e-6,energy_reference=d.accounted(m,s))
        other,_,state,*_=restart.unpack(json.dumps(blob))
        self.assertEqual(other,m);self.assertEqual(d.step(m,s,1e-6),d.step(other,state.drive,1e-6))
        c=adapter.reference();c['mesh_contact']=asdict(mesh.Parameters(.004))
        built,*_=adapter.build(c);self.assertEqual(built.mesh_contact.backlash_rad,.004)
        for bad in (-1.,True,float('nan')):
            with self.assertRaises(ValueError):mesh.Parameters(bad)
        c['mesh_contact']['unknown']=1
        with self.assertRaises(ValueError):adapter.build(c)

    def test_reversal_traverses_free_play_to_opposite_flank(self):
        m,s=self.fixture();mm=m.mechanical;env=e.Environment(mm,())
        q=np.array(s.q);q[-2]=0.;q[-1]=-.004
        v=np.zeros(mm.size);v[-2]=-32.
        start=h.State(replace(s,q=tuple(q),v=tuple(v)))
        fixed=tuple(i for i in range(mm.size-2) if i!=6);samples=[]
        end,row=stiff.advance(m,env,start,.02,fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,tolerance=1e-8,maximum_step=.0001,
                             sample_times=np.linspace(0.,.02,101),on_sample=samples.append)
        phases=[state.drive.q[-2]/m.electrical.gear.ratio-state.drive.q[-1] for state in samples]
        self.assertTrue(row['completed_interval']);self.assertLess(min(phases),-.001);self.assertGreater(max(phases),.001)
        self.assertTrue(any(abs(x)<.001 for x in phases))
        self.assertLess(abs(row['energy_error_J']),1e-6)


if __name__=='__main__':unittest.main()
