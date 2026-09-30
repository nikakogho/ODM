from dataclasses import replace
import unittest
import numpy as np
from scripts import test_n10_thermal as fixture,n10_thermal as thermal,n05_stiff_interval as stiff
from experiments import variational_electrical as d,variational_hybrid as h


class Load:
    def __init__(self,size):self.size=size
    def __call__(self,q,v):
        force=np.zeros(self.size);force[6]=100.
        return force,0.
    def potential(self,q):return -100.*q[6]


class Tests(unittest.TestCase):
    def fixture(self):
        m,s=fixture.Tests().fixture();m=replace(m,thermal=replace(m.thermal,conductance_W_K=(0.,)*9))
        q=np.array(s.q);q[-2:]=0.;s=replace(s,q=tuple(q),v=(0.,)*len(s.v),isolated=False)
        return m,s

    def hot(self,m,s,index,fraction=1.):
        temp=m.thermal.derate_K[index]+fraction*(m.thermal.shutdown_K[index]-m.thermal.derate_K[index])
        energy=list(s.thermal_energy);energy[index]=(temp-m.thermal.ambient_K)*m.thermal.capacity_J_K[index]
        return replace(s,thermal_energy=tuple(energy))

    def test_linear_fade_and_invalid_thresholds(self):
        m,s=self.fixture()
        for fraction in (0.,.25,.5,.75,1.):
            hot=self.hot(m,s,7,fraction)
            self.assertAlmostEqual(d.capacity_limits(m,hot.thermal_energy,(10.,20.))[1],20.*(1-fraction))
        with self.assertRaises(ValueError):thermal.Parameters(derate_K=(400.,)*9,shutdown_K=(300.,)*9)

    def test_motor_esc_battery_heat_reduce_request_both_directions(self):
        m,s=self.fixture();n=m.mechanical.size
        for sign in (-1.,1.):
            y,rhs,_=d.interval(m,s,request=sign*1e6)
            self.assertGreater(sign*rhs(y)[2*n],0.)
            for index in (0,1,2):
                y,rhs,_=d.interval(m,self.hot(m,s,index),request=sign*1e6)
                self.assertEqual(rhs(y)[2*n],0.)

    def test_hot_brake_cannot_pass_static_reaction_gate(self):
        m,s=self.fixture();load=Load(m.mechanical.size)
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        cold=replace(s,mode='brake');hot=self.hot(m,cold,7)
        y,rhs,_=d.interval(m,cold,brake_capacity=10.,environment=load,fixed=fixed)
        rhs(y)
        y,rhs,_=d.interval(m,hot,brake_capacity=10.,environment=load,fixed=fixed)
        with self.assertRaises(d.CapacityTransition):rhs(y)
        self.assertEqual(h.select(m,cold,(0.,10.),environment=load,fixed=fixed)[1],0)
        self.assertEqual(h.select(m,hot,(0.,10.),environment=load,fixed=fixed)[1],2)

    def test_actual_hot_motion_vs_cold_hold(self):
        m,s=self.fixture();load=Load(m.mechanical.size)
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        ends=[]
        for start in (s,self.hot(m,s,7)):
            end,row=stiff.advance(m,load,h.State(start),.005,fixed=fixed,clutch_capacity=0.,brake_capacity=10.,isolated=True,tolerance=1e-8,maximum_step=.0002)
            self.assertTrue(row['completed_interval']);self.assertLess(abs(row['energy_error_J']),1e-6)
            self.assertLess(row['thermal_partition_error_J'],1e-7);ends.append(end)
        self.assertEqual(ends[0].drive.q[6],s.q[6]);self.assertEqual(ends[0].modes[1],0)
        self.assertGreater(ends[1].drive.q[6]-s.q[6],1e-6);self.assertEqual(ends[1].modes[1],2)

    def test_heating_triggers_capacity_event_at_analytic_time(self):
        m,s=self.fixture();capacities=list(m.thermal.capacity_J_K);capacities[7]=1.
        conductance=[0.]*9;conductance[7]=100.
        p=replace(m.thermal,capacity_J_K=tuple(capacities),conductance_W_K=tuple(conductance),ambient_K=600.)
        m=replace(m,thermal=p);stores=[0.]*9;stores[7]=420.-600.
        s=replace(s,thermal_energy=tuple(stores),mode='brake');load=Load(m.mechanical.size)
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        y,rhs,_=d.interval(m,s,brake_capacity=10.,environment=load,fixed=fixed);rhs(y)
        required=abs(rhs.last_reactions['brake'])
        critical=p.shutdown_K[7]-(required/10.)*(p.shutdown_K[7]-p.derate_K[7])
        expected=-np.log((600.-critical)/(600.-420.))/100.
        self.assertGreater(expected,0.);self.assertLess(expected,.02)
        for tol in (1e-7,1e-8):
            end,row=stiff.advance(m,load,h.State(s,(2,0)),.02,fixed=fixed,clutch_capacity=0.,brake_capacity=10.,isolated=True,tolerance=tol,maximum_step=.0002)
            self.assertEqual(row['event'],'brake_capacity')
            self.assertAlmostEqual(row['duration_s'],expected,delta=1e-7)
            self.assertLess(row['thermal_partition_error_J'],10*tol)


if __name__=='__main__':unittest.main()
