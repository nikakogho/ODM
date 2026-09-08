import math
import random
import unittest
from simulation.src.odm_sim import stage12a3_transport as m


class TransportTests(unittest.TestCase):
    def assertVector(self,a,b,tol=1e-10):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,delta=tol)

    def cut(self,**kw):
        return m.moving_cut(**dict(normal=1,label_rate=-2.,tangent=(1.1,0,0),boundary_velocity=(0,0,0),density=.2,ea=100.,**kw))

    def test_stationary_guide_is_not_stationary_material(self):
        r=self.cut(); self.assertVector(r['material_velocity'],(2.2,0,0))
        self.assertAlmostEqual(r['traction_power'],22.)
        self.assertEqual(r['cut_power'],0.)
        self.assertAlmostEqual(r['outward_mass_rate'],.4)

    def test_material_endpoint_has_no_transport(self):
        r=m.moving_cut(normal=-1,label_rate=0,tangent=(1.1,0,0),boundary_velocity=(2,0,0),density=.2,ea=100)
        self.assertEqual(r['outward_energy_rate'],0)
        self.assertAlmostEqual(r['traction_power'],-20.)

    def test_opposite_cuts_cancel_uniform_throughflow(self):
        a=self.cut(); b=m.moving_cut(normal=-1,label_rate=-2,tangent=(1.1,0,0),boundary_velocity=(0,0,0),density=.2,ea=100)
        for k in ('outward_mass_rate','outward_energy_rate','net_energy_rate'):
            self.assertAlmostEqual(a[k]+b[k],0)
        self.assertVector(m.add(a['outward_momentum_rate'],b['outward_momentum_rate']),(0,0,0))

    def test_uniform_stretching_moving_domain_reynolds_identity(self):
        # x(s,t)=lambda(t)*s + U*t; independent exact integral derivative.
        rho=.2; ea=100; lam=1.1; ld=.3; u=.4; a=.2; b=1.4; ad=.15; bd=.25
        def energy(t):
            aa=a+ad*t; bb=b+bd*t; ll=lam+ld*t
            kinetic=.5*rho*(ld**2*(bb**3-aa**3)/3+ld*u*(bb**2-aa**2)+u*u*(bb-aa))
            return kinetic+.5*ea*(ll-1)**2*(bb-aa)
        rates=[]
        for s,sd,n in ((a,ad,-1),(b,bd,1)):
            rates.append(m.moving_cut(normal=n,label_rate=sd,tangent=(lam,0,0),boundary_velocity=(ld*s+u+lam*sd,0,0),density=rho,ea=ea)['net_energy_rate'])
        h=1e-6
        self.assertAlmostEqual(sum(rates),(energy(h)-energy(-h))/(2*h),delta=1e-8)

    def test_exact_integer_cell_shift(self):
        cells=tuple(m.Cell.uniform(1,(i,0,0),i) for i in range(8))
        for sign in (-1,1):
            r,f=m.advect(cells,speed=sign,dt=1,ds=1,periodic=True)
            self.assertEqual(r,(cells[-1],*cells[:-1]) if sign>0 else (*cells[1:],cells[0]))
            self.assertEqual(f,(0.,)*6)

    def test_zero_flow_exact(self):
        c=(m.Cell.uniform(1,(1,2,3)),)*3
        self.assertEqual(m.advect(c,speed=0,dt=100,ds=1)[0],c)

    def test_open_boundary_ledgers_randomized(self):
        rng=random.Random(123)
        for _ in range(1000):
            c=tuple(m.Cell.uniform(rng.uniform(.1,2),tuple(rng.uniform(-3,3) for _ in range(3)),rng.random()) for i in range(8))
            reservoir=m.Cell.uniform(.7,(2,-1,3),.8); sign=rng.choice((-1,1))
            r,f=m.advect(c,speed=sign,dt=rng.random(),ds=1,left=reservoir,right=reservoir)
            self.assertVector(tuple(b-a for a,b in zip(m.totals(c),m.totals(r))),f)
            self.assertTrue(all(x.unresolved_kinetic>=-1e-12 for x in r))

    def test_mixing_is_visible_not_deleted_or_called_heat(self):
        a=m.Cell.uniform(1,(1,0,0)); b=m.Cell.uniform(1,(-1,0,0))
        r,_=m.advect((a,b),speed=1,dt=.5,ds=1,periodic=True)
        self.assertAlmostEqual(sum(c.unresolved_kinetic for c in r),1)
        self.assertEqual(m.totals(r),m.totals((a,b)))

    def test_galilean_boost_preserves_mixing(self):
        def run(boost):
            cells=tuple(m.Cell.uniform(1,(v+boost,0,0)) for v in (-1,2,3,0))
            return m.advect(cells,speed=1,dt=.3,ds=1,periodic=True)[0]
        self.assertVector(tuple(c.unresolved_kinetic for c in run(0)),tuple(c.unresolved_kinetic for c in run(10)))

    def test_smooth_advection_refines(self):
        errors=[]
        for n in (32,64,128):
            ds=1/n; cells=tuple(m.Cell.uniform(ds,(1,0,0),ds*(2+math.sin(2*math.pi*(i+.5)/n))) for i in range(n))
            for _ in range(n//2): cells,_=m.advect(cells,speed=1,dt=.5/n,ds=ds,periodic=True)
            errors.append(sum(abs(c.strain_energy/ds-(2+math.sin(2*math.pi*((i+.5)/n-.25))))*ds for i,c in enumerate(cells)))
        self.assertTrue(all(b<a*.6 for a,b in zip(errors,errors[1:])),errors)

    def test_flow_reversal_ledger(self):
        c=tuple(m.Cell.uniform(1,(i,0,0),i) for i in range(5)); initial=m.totals(c); ledger=[0.]*6
        for speed in (1,-1,1,-1,0):
            c,f=m.advect(c,speed=speed,dt=.5,ds=1,left=m.Cell.uniform(1,(5,0,0)),right=m.Cell.uniform(1,(-2,0,0)))
            ledger=[a+b for a,b in zip(ledger,f)]
        self.assertVector(tuple(b-a for a,b in zip(initial,m.totals(c))),ledger)

    def test_invalid_states(self):
        for args in ((0,(0,0,0),0,0),(1,(2,0,0),0,0),(1,(0,0,0),-1,0),(float('nan'),(0,0,0),0,0)):
            with self.assertRaises(m.p.EnergyError): m.Cell(*args)

    def test_invalid_steps(self):
        c=(m.Cell.uniform(1,(0,0,0)),)*2
        for kwargs in ({'dt':2},{'dt':0},{'speed':float('nan')},{'periodic':False}):
            args=dict(speed=1,dt=.5,ds=1,periodic=True); args.update(kwargs)
            with self.assertRaises(m.p.EnergyError): m.advect(c,**args)

    def test_invalid_cut(self):
        for key,value in (('normal',0),('tangent',(0,0,0)),('density',0)):
            args=dict(normal=1,label_rate=0,tangent=(1,0,0),boundary_velocity=(0,0,0),density=1,ea=1); args[key]=value
            with self.assertRaises(m.p.EnergyError): m.moving_cut(**args)

    def test_straight_uniform_guide_no_contact(self):
        r=m.steady_guide(reference_speed=2,inlet_tangent=(1.1,0,0),outlet_tangent=(1.1,0,0),density=.2,ea=100)
        self.assertVector(r['contact_force_on_cable'],(0,0,0))
        self.assertAlmostEqual(r['required_contact_power'],0)

    def test_bent_guide_includes_momentum_flux(self):
        r=m.steady_guide(reference_speed=2,inlet_tangent=(1.1,0,0),outlet_tangent=(0,1.1,0),density=.2,ea=100)
        # rho*q*v=.88 N; tension=10 N. Tension-only misses this term.
        self.assertVector(r['contact_force_on_cable'],(9.12,-9.12,0))
        self.assertAlmostEqual(r['required_contact_power'],0)
        self.assertVector(r['reaction_on_guide'],(-9.12,9.12,0))

    def test_slack_flow_turn_still_needs_contact(self):
        r=m.steady_guide(reference_speed=2,inlet_tangent=(1,0,0),outlet_tangent=(0,1,0),density=.2,ea=100)
        self.assertVector(r['contact_force_on_cable'],(-.8,.8,0))
        self.assertFalse(r['friction_feasibility_verified'])

    def test_guide_reversal_force_even_power_odd(self):
        args=dict(inlet_tangent=(1.1,0,0),outlet_tangent=(0,1.2,0),density=.2,ea=100)
        a=m.steady_guide(reference_speed=2,**args); b=m.steady_guide(reference_speed=-2,**args)
        self.assertVector(a['contact_force_on_cable'],b['contact_force_on_cable'])
        self.assertAlmostEqual(a['required_contact_power'],-b['required_contact_power'])

    def test_guide_energy_includes_strain_and_kinetic_transport(self):
        r=m.steady_guide(reference_speed=2,inlet_tangent=(1.1,0,0),outlet_tangent=(1.2,0,0),density=.2,ea=100)
        expected=2*(.5*.2*(2.4**2-2.2**2)+.5*100*(.2**2-.1**2))-2*(20*1.2-10*1.1)
        self.assertAlmostEqual(r['required_contact_power'],expected)
        self.assertNotAlmostEqual(r['required_contact_power'],-2*(20*1.2-10*1.1))


if __name__=='__main__': unittest.main()
