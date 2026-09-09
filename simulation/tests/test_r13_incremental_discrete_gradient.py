import json
from pathlib import Path
import unittest
import numpy as np
from simulation.scripts import r13_discrete_gradient_contact as original
from simulation.scripts import r13_incremental_discrete_gradient as incremental
from simulation.scripts import r13_penalty_jacobian_probe as geometry
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.r13_monolithic_coulomb import step

ROOT=Path(__file__).resolve().parents[2]


class IncrementalGradientTests(unittest.TestCase):
    def test_force_agreement_and_discrete_work(self):
        rng=np.random.default_rng(19)
        for scale in (1e-3,1e-5,1e-7):
            for case in range(5):
                x=np.array([[.9,-.2,0.],[.85,0.,.1],[1.,.2,0.]])
                rest=np.linalg.norm(np.diff(x,axis=0),axis=1)*(1+rng.uniform(-.01,.01,size=2))
                delta=rng.normal(size=x.shape)*scale; ea=2.5e6; k=1e6; radius=1.
                old=original.forces(x,x+delta,rest,ea,k,radius)
                new=incremental.forces(x,delta,rest,ea,k,radius)
                np.testing.assert_allclose(new,old,rtol=1e-10,atol=2e-8)
                e0=sum(geometry.evaluate(x,rest,ea,k,radius)[1:3]); e1=sum(geometry.evaluate(x+delta,rest,ea,k,radius)[1:3])
                self.assertLess(abs(e1-e0+np.sum(new*delta)),1e-9)
                self.assertLess(abs(np.sum(np.cross(x+.5*delta,new)[:,2])),1e-8)

    def test_sub_ulp_displacement_retains_spring_response(self):
        x=np.array([[2.,0.,0.],[2.,1.00001,0.]])
        delta=np.zeros_like(x); delta[1,1]=1e-17; rest=np.array([1.]); ea=2.5e6
        np.testing.assert_array_equal(x+delta,x)
        baseline=incremental.forces(x,np.zeros_like(x),rest,ea,1.,.1)
        changed=incremental.forces(x,delta,rest,ea,1.,.1)
        expected=.5*ea*delta[1,1]
        self.assertAlmostEqual((changed[0,1]-baseline[0,1])/expected,1.,delta=.001)
        np.testing.assert_array_equal(original.forces(x,x+delta,rest,ea,1.,.1),original.forces(x,x,rest,ea,1.,.1))

    def test_previously_failing_mesh64_early_steps(self):
        fixture=json.loads((ROOT/'simulation/results/r13-prepared-40N-three-mesh-family/summary.json').read_bytes())
        row=next(r for r in fixture['rows'] if r['mesh']==64)
        x=np.array(row['positions']); rest=np.array(row['reference_lengths']); mass=np.zeros(len(x))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        external=np.zeros_like(x); external[-1]=40*(x[-1]-x[-2])/np.linalg.norm(x[-1]-x[-2])
        model=Model(rest,mass,pinned=(0,),external_forces=external)
        for dt,count in ((1e-5,1),(5e-6,40)):
            xx=x.copy(); vv=np.zeros_like(x); angle=0.; omega=0.; guess=None
            for i in range(count):
                result=step(model,xx,vv,angle,omega,dt,torque=5*np.sin(np.pi*(i+1)*dt/.01)**2,
                            solver='banded',tolerance=1e-10,impulse_guess=guess)
                self.assertLessEqual(result.residual_m_s,1e-10)
                self.assertLess(abs(result.energy_defect_J),1e-9)
                xx,vv,angle,omega,guess=result.positions,result.velocity,result.angle,result.omega,result.impulses


if __name__=='__main__': unittest.main()
