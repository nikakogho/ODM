import unittest
import numpy as np
from simulation.src.odm_sim import r13_penalty_contact as m


class PenaltyReferenceTests(unittest.TestCase):
    def test_warm_impulse_is_feasible_passive_and_recovers_cold_solution(self):
        rng=np.random.default_rng(130914); count=8; v=rng.normal(size=(count+1,3)); mass=rng.uniform(.1,1.,count+1)
        normals=rng.normal(size=(count,3)); normals/=np.linalg.norm(normals,axis=1)[:,None]
        t=rng.uniform(.2,.8,count); normal=rng.uniform(1.,100.,count)
        cold=m.friction(v,mass,normals,t,normal,.2,.01,10000)
        for warm in (cold[1],rng.normal(size=(count,3))*100.,-cold[1]):
            result=m.friction(v,mass,normals,t,normal,.2,.01,10000,1e-12,warm)
            np.testing.assert_allclose(result[0],cold[0],atol=1e-11,rtol=0)
            self.assertGreaterEqual(result[2],0.); self.assertLess(result[3],1e-12)
            self.assertTrue(np.all(np.linalg.norm(result[1],axis=1)<=.2*normal*.01+1e-14))
        reused=m.friction(v,mass,normals,t,normal,.2,.01,10000,1e-12,cold[1])
        self.assertLessEqual(reused[-1],2)

    def test_warm_step_restarts_with_owned_guesses(self):
        x=np.array([[.032,-.01,0.],[.032,.01,0.]])
        v=np.array([[0.,.1,0.],[0.,.1,0.]]); rest=np.array([.01999]); mass=np.array([.01,.01])
        warm=np.zeros((2,1,3)); external=np.zeros_like(x); args=(rest,mass,2.5e6,1e9,.0325,.2,external,1e-8)
        for _ in range(3): x,v,warm,*_=m.step_warm(x,v,warm,*args)
        saved=(x.copy(),v.copy(),warm.copy())
        for _ in range(4): x,v,warm,*_=m.step_warm(x,v,warm,*args)
        xr,vr,wr=saved
        for _ in range(4): xr,vr,wr,*_=m.step_warm(xr,vr,wr,*args)
        np.testing.assert_array_equal(xr,x); np.testing.assert_array_equal(vr,v); np.testing.assert_array_equal(wr,warm)

    def test_exact_stick_candidate_satisfies_all_coupled_contacts(self):
        count=64; mass=np.linspace(.1,1.,count+1); angles=np.linspace(0.,3.,count)
        normals=np.column_stack((np.cos(angles),np.sin(angles),np.zeros(count)))
        weights=np.full(count,.5); normal=np.full(count,1e9)
        v=np.random.default_rng(13).normal(size=(count+1,3))*.01
        result,impulse,heat,residual,iterations=m.friction(v,mass,normals,weights,normal,.2,.01)
        self.assertEqual(iterations,0); self.assertLess(residual,1e-12); self.assertGreaterEqual(heat,0.)
        for i in range(count):
            cv=.5*(result[i]+result[i+1]); tangent=cv-np.dot(cv,normals[i])*normals[i]
            np.testing.assert_allclose(tangent,0.,atol=1e-12)

    def test_step_matches_explicit_symmetric_composition(self):
        x=np.array([[.032,-.01,0.],[.032,.01,0.]])
        v=np.array([[0.,.1,0.],[0.,.1,0.]]); rest=np.array([.01999]); mass=np.array([.01,.01])
        external=np.zeros_like(x); dt=1e-8
        f,_,_,n,t,nf=m.evaluate(x,rest,2.5e6,1e9,.0325)
        a,_,h1,_,_=m.friction(v,mass,n,t,nf,.2,dt/2)
        middle=a+dt/2*f/mass[:,None]; expected_x=x+dt*middle
        f,_,_,n,t,nf=m.evaluate(expected_x,rest,2.5e6,1e9,.0325)
        expected_v,_,h2,_,_=m.friction(middle+dt/2*f/mass[:,None],mass,n,t,nf,.2,dt/2)
        actual=m.step(x,v,rest,mass,2.5e6,1e9,.0325,.2,external,dt)
        np.testing.assert_array_equal(actual[0],expected_x); np.testing.assert_array_equal(actual[1],expected_v)
        self.assertEqual(actual[2],h1+h2)

    def test_conservative_force_matches_energy_gradient_including_contact(self):
        x=np.array([[.034,-.01,0.],[.031,.005,.001],[.034,.02,.003]])
        rest=np.linalg.norm(np.diff(x,axis=0),axis=1)*.999
        f,*_=m.evaluate(x,rest,2.5e6,1e9,.0325)
        for i in range(3):
            for j in range(3):
                a=x.copy(); b=x.copy(); a[i,j]+=1e-8; b[i,j]-=1e-8
                ra=m.evaluate(a,rest,2.5e6,1e9,.0325); rb=m.evaluate(b,rest,2.5e6,1e9,.0325)
                derivative=((ra[1]+ra[2])-(rb[1]+rb[2]))/2e-8
                self.assertAlmostEqual(f[i,j],-derivative,delta=2e-5)

    def test_no_contact_no_compression_and_internal_momentum(self):
        x=np.array([[.1,0.,0.],[.1,.1,0.],[.1,.2,0.]])
        f,axial,contact,*_=m.evaluate(x,np.array([.11,.11]),2.5e6,1e9,.0325)
        np.testing.assert_array_equal(f,0.); self.assertEqual(axial+contact,0.)
        f,*_=m.evaluate(x,np.array([.09,.08]),2.5e6,1e9,.0325)
        np.testing.assert_allclose(np.sum(f,axis=0),0.,atol=1e-10)

    def test_friction_single_contact_exact_stop_or_sliding_and_heat(self):
        n=np.array([[1.,0.,0.]]); t=np.array([.5]); normal=np.array([10.]); mass=np.array([1.,1.])
        for speed in (.01,1.):
            v=np.array([[0.,speed,0.],[0.,speed,0.]])
            result,impulse,heat,residual,_=m.friction(v,mass,n,t,normal,.2,.1)
            expected=max(0.,speed-.1)
            np.testing.assert_allclose(result[:,1],expected,atol=1e-14)
            self.assertAlmostEqual(heat,speed**2-expected**2)
            self.assertLessEqual(np.linalg.norm(impulse[0]),.2+1e-14); self.assertLess(residual,1e-12)

    def test_many_contacts_are_passive_and_impulse_balances_momentum(self):
        rng=np.random.default_rng(130913)
        for _ in range(20):
            count=8; v=rng.normal(size=(count+1,3)); mass=rng.uniform(.01,1.,count+1)
            normals=rng.normal(size=(count,3)); normals/=np.linalg.norm(normals,axis=1)[:,None]
            t=rng.uniform(.1,.9,count); normal=rng.uniform(1.,100.,count)
            result,impulse,heat,residual,_=m.friction(v,mass,normals,t,normal,.2,.001,1000)
            self.assertGreaterEqual(heat,-1e-12); self.assertLess(residual,1e-10)
            np.testing.assert_allclose(np.sum(mass[:,None]*(result-v),axis=0),impulse.sum(axis=0),atol=1e-14)
            self.assertTrue(np.all(np.linalg.norm(impulse,axis=1)<=.2*normal*.001+1e-14))
            np.testing.assert_allclose(np.sum(normals*impulse,axis=1),0.,atol=1e-15)


if __name__=='__main__': unittest.main()
