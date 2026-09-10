import unittest
import numpy as np
from . import r09_moving_carrier as m
from . import r09_compiled as fast


class EnergyTransportTests(unittest.TestCase):
    def test_discrete_dual_gradient_identity(self):
        rng=np.random.default_rng(418)
        for _ in range(100):
            g=rng.normal(size=(2,3));p=np.vstack((np.zeros(3),g[0],g.sum(axis=0)))
            lengths=np.linalg.norm(g,axis=1);t=100.*np.maximum(0.,lengths-1.);stress=g*(t/lengths)[:,None]
            star=m.transport.geometry_gradient(p,1.,100.,'energy_centered',1.)[1]
            psi=t+t*t/200.
            self.assertAlmostEqual((stress[1]-stress[0])@star,psi[1]-psi[0],places=10)

    def test_mixed_taut_slack_spatial_power_and_momentum(self):
        rng=np.random.default_rng(172)
        for speed in (-.5,.5):
            for _ in range(12):
                model=m.Model(transport='energy_centered');y=m.initial(model,length=1.,speed=speed)
                g=rng.normal(size=(4,3));g/=np.linalg.norm(g,axis=1)[:,None];g*=rng.uniform(.5,1.5,(4,1))
                y[8:20]=(.25*np.cumsum(g,axis=0)).ravel();y[20:32]=rng.normal(0.,.2,12)
                d,r=m.evaluate(model,y);eps=1e-7
                lo=m.evaluate(model,y-eps*d)[1];hi=m.evaluate(model,y+eps*d)[1]
                self.assertLess(abs((hi['accounted']-lo['accounted'])/(2*eps)),2e-6)
                np.testing.assert_allclose((hi['momentum']-lo['momentum'])/(2*eps),0.,atol=1e-8)
                compiled=fast.evaluate_raw(fast.parameters(model),y,np.zeros(3),np.zeros(3),0.,True)
                np.testing.assert_allclose(compiled[0],d,atol=1e-8,rtol=1e-10)

    def test_open_cable_angular_transport_error_refines(self):
        from simulation.src.odm_sim import r10_planar_cable as base
        errors=[]
        for n in (8,16,32,64):
            x=np.linspace(0.,1.,n+1);p=np.column_stack((1.02*x,.02*np.sin(x),.01*np.cos(x)))
            v=np.column_stack((.02*np.cos(x),.01*np.sin(x),.03*x));model=base.Model(dimension=3,cells=n,gravity=(0.,0.,0.),viscosity=0.)
            state=base.State(0.,1.,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.))
            r=m.transport.evaluate(model,state,-.1,0.,((0.,0.,0.),(0.,0.,0.)),'energy_centered')
            weights=np.ones(n+1);weights[[0,-1]]=.5;mass=model.rho/n*weights;dm=model.rho*.1/n*weights
            dh=np.sum(dm[:,None]*np.cross(p,v)+mass[:,None]*(np.cross(r['position_rate'],v)+np.cross(p,r['acceleration'])),axis=0)
            errors.append(float(np.linalg.norm(dh-r['angular_impulse_rate'])))
        self.assertLess(errors[-1],1e-5)
        for coarse,fine in zip(errors,errors[1:]):self.assertLess(fine,.4*coarse)
