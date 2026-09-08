from dataclasses import replace
import math
import random
import unittest
from simulation.src.odm_sim import stage12a3_endpoint_ports as m


class EndpointTests(unittest.TestCase):
    def pair(self, a=None, b=None, **kw):
        args=dict(length=1., payout=-.1, ea=1000., termination_k=5000., cable_c=10., termination_c=20.)
        args.update(kw)
        return m.reduced_pair(a or m.Endpoint((0,0,0)), b or m.Endpoint((1.1,0,0)), **args)

    def test_off_center_velocity(self):
        a=m.Endpoint((0,0,0),(1,0,0),(0,0,2),(0,1,0))
        self.assertEqual(a.velocity,(-1,0,0))

    def test_off_center_torque_and_work(self):
        a=m.Endpoint((0,0,0),(1,0,0),(0,0,2),(0,1,0))
        w=a.wrench((3,0,0))
        self.assertEqual(w['torque_about_center_n_m'],(0,0,-3))
        self.assertEqual(w['point_power_w'],-3)
        self.assertEqual(w['power_transfer_residual_w'],0)

    def test_two_moving_endpoints_energy_identity(self):
        r=self.pair(m.Endpoint((0,0,0),(.2,.3,0)),m.Endpoint((1.1,0,0),(-.3,0,0)))
        self.assertAlmostEqual(r['energy_residual_w'],0)
        self.assertNotEqual(r['a']['point_power_w'],r['endpoint_power_w'])

    def test_stationary_anchor_recovers_old_power(self):
        r=self.pair(m.Endpoint((0,0,0),(.1,.2,0)))
        self.assertAlmostEqual(r['a']['point_power_w'],r['law']['body_endpoint_power_w'])
        self.assertEqual(r['b']['point_power_w'],0)

    def test_equal_opposite_force_and_total_moment(self):
        r=self.pair(m.Endpoint((0,0,0),offset_world_m=(0,.1,0)),m.Endpoint((1.1,0,0),offset_world_m=(0,-.2,.1)))
        self.assertEqual(r['total_force_n'],m.ZERO)
        self.assertLess(m.cable.norm(r['total_moment_n_m']),1e-12)

    def test_rigid_translation_changes_no_pair_work(self):
        a=m.Endpoint((0,0,0),(.1,.2,.3)); b=m.Endpoint((1.1,0,0),(.3,.4,.5))
        x=self.pair(a,b); boost=(10,-5,3)
        y=self.pair(replace(a,velocity_m_per_s=m.cable.add(a.velocity_m_per_s,boost)),replace(b,velocity_m_per_s=m.cable.add(b.velocity_m_per_s,boost)))
        self.assertAlmostEqual(x['endpoint_power_w'],y['endpoint_power_w'])
        self.assertAlmostEqual(x['law']['tension_n'],y['law']['tension_n'])

    def test_world_translation_preserves_wrench(self):
        a=m.Endpoint((0,0,0)); b=m.Endpoint((1.1,0,0)); shift=(4,8,-2)
        x=self.pair(a,b); y=self.pair(replace(a,center_m=m.cable.add(a.center_m,shift)),replace(b,center_m=m.cable.add(b.center_m,shift)))
        for k in ('a','b'): self.assertAlmostEqual(m.cable.norm(m.cable.sub(x[k]['force_n'],y[k]['force_n'])),0)

    def test_rigid_rotation_covariance(self):
        rotate=lambda v:(-v[1],v[0],v[2])
        a=m.Endpoint((0,0,0),(.1,.2,.3),(.2,0,.1),(0,.1,0)); b=m.Endpoint((1.1,.3,.2))
        def transformed(e): return m.Endpoint(*(rotate(getattr(e,k)) for k in ('center_m','velocity_m_per_s','angular_velocity_rad_per_s','offset_world_m')))
        x=self.pair(a,b); y=self.pair(transformed(a),transformed(b))
        self.assertAlmostEqual(x['endpoint_power_w'],y['endpoint_power_w'])
        self.assertLess(m.cable.norm(m.cable.sub(rotate(x['a']['force_n']),y['a']['force_n'])),1e-12)

    def test_force_is_negative_potential_gradient(self):
        a=m.Endpoint((0,.1,.2)); b=m.Endpoint((1.1,.3,.4)); h=1e-6
        x=self.pair(a,b,payout=0,cable_c=0,termination_c=0)
        for i in range(3):
            plus=list(a.center_m); minus=list(a.center_m); plus[i]+=h; minus[i]-=h
            ep=self.pair(replace(a,center_m=plus),b,payout=0,cable_c=0,termination_c=0)['law']['stored_energy_j']
            em=self.pair(replace(a,center_m=minus),b,payout=0,cable_c=0,termination_c=0)['law']['stored_energy_j']
            self.assertAlmostEqual(-(ep-em)/(2*h),x['a']['force_n'][i],places=6)

    def test_slack_and_coincident_geometry(self):
        self.assertEqual(self.pair(length=2.)['a']['force_n'],m.ZERO)
        with self.assertRaises(m.EnergyError): self.pair(b=m.Endpoint((0,0,0)))

    def test_invalid_vectors_rejected(self):
        for value in ((1,2), (1,math.nan,3), (0,True,0), 'abc'):
            with self.subTest(value=value),self.assertRaises(m.EnergyError): m.Endpoint(value)

    def test_random_5000_rotating_moving_pairs(self):
        rng=random.Random(12301)
        def v(): return tuple(rng.uniform(-2,2) for _ in range(3))
        for _ in range(5000):
            a=m.Endpoint(v(),v(),v(),v()); b=m.Endpoint(v(),v(),v(),v())
            r=self.pair(a,b,length=rng.uniform(.2,5),payout=rng.uniform(-2,2))
            self.assertLess(abs(r['energy_residual_w']),1e-8)
            self.assertLess(m.cable.norm(r['total_moment_n_m']),1e-9)
            for key in ('a','b'): self.assertLess(abs(r[key]['power_transfer_residual_w']),1e-9)


class DistributedBoundaryTests(unittest.TestCase):
    def run_port(self,**kw):
        args=dict(a=m.Endpoint((0,0,0),(.1,0,0),(0,0,1),(0,.1,0)),b=m.Endpoint((2.2,.1,0),(-.2,0,0)),internal_positions=[(1.1,.2,.1)],internal_velocities=[(.3,.2,.1)],rest_lengths=[1.,1.],ea=1000.,damping=10.)
        args.update(kw); return m.distributed_endpoints(**args)

    def test_nodal_and_rigid_endpoint_power_close(self):
        r=self.run_port(); self.assertLess(abs(r['energy_residual_w']),1e-10)
        self.assertGreater(r['damping_power_w'],0)

    def test_direct_legacy_kernel_forces_unchanged(self):
        a=m.Endpoint((0,0,0)); b=m.Endpoint((2.2,0,0))
        x=self.run_port(a=a,b=b,internal_positions=[(1.1,0,0)],internal_velocities=[m.ZERO])
        y=m.cable.distributed_axial_forces([a.position,(1.1,0,0),b.position],[m.ZERO]*3,[1.,1.],1000,10.)
        self.assertEqual(x['nodal_forces_n'],y['nodal_forces_n'])

    def test_stored_energy_rate_finite_difference(self):
        h=1e-7
        a=m.Endpoint((0,0,0),(.1,0,0)); b=m.Endpoint((2.2,0,0),(-.2,0,0)); p=(1.1,.1,0); v=(.3,.2,0)
        r=self.run_port(a=a,b=b,internal_positions=[p],internal_velocities=[v])
        def shifted(dt):
            return self.run_port(a=replace(a,center_m=m.cable.add(a.center_m,m.cable.scale(a.velocity,dt))),b=replace(b,center_m=m.cable.add(b.center_m,m.cable.scale(b.velocity,dt))),internal_positions=[m.cable.add(p,m.cable.scale(v,dt))],internal_velocities=[v])['strain_energy_j']
        self.assertAlmostEqual((shifted(h)-shifted(-h))/(2*h),r['stored_energy_rate_w'],places=5)

    def test_endpoint_forces_need_not_be_equal_without_internal_nodes(self):
        r=self.run_port()
        end_force=m.cable.add(r['a']['force_n'],r['b']['force_n'])
        self.assertGreater(m.cable.norm(end_force),1.)
        self.assertLess(m.cable.norm(m.cable.add(end_force,r['nodal_forces_n'][1])),1e-10)

    def test_slack_law_mismatch_is_exposed_not_hidden(self):
        a=m.Endpoint((0,0,0)); b=m.Endpoint((.9,0,0),(2,0,0))
        distributed=m.distributed_endpoints(a,b,[],[],[1.],100.,10.)
        reduced=m.reduced_pair(a,b,length=1.,payout=0.,ea=100.,termination_k=1e10,cable_c=10.,termination_c=0.)
        self.assertAlmostEqual(distributed['segment_tensions_n'][0],10.)
        self.assertEqual(reduced['law']['tension_n'],0.)
        self.assertGreater(distributed['damping_power_w'],0.)

    def test_explicit_candidate_removes_slack_force(self):
        a=m.Endpoint((0,0,0)); b=m.Endpoint((.9,0,0),(2,0,0))
        r=m.distributed_endpoints(a,b,[],[],[1.],100.,10.,force_law='taut_only_candidate')
        self.assertEqual(r['segment_tensions_n'],(0.,))
        self.assertEqual(r['damping_power_w'],0.)
        self.assertEqual(r['energy_residual_w'],0.)

    def test_candidate_taut_off_switch_exact(self):
        a=self.run_port(); b=self.run_port(force_law='taut_only_candidate')
        for key in ('nodal_forces_n','segment_tensions_n','strain_energy_j','energy_residual_w'):
            self.assertEqual(a[key],b[key])

    def test_unknown_force_law_rejected(self):
        with self.assertRaises(m.EnergyError): self.run_port(force_law='automatic')

    def test_bad_node_count_and_zero_segment_rejected(self):
        with self.assertRaises(ValueError): self.run_port(internal_velocities=[])
        with self.assertRaises(ValueError): self.run_port(internal_positions=[(0,.1,0)])

    def test_random_2000_distributed_states(self):
        rng=random.Random(12302)
        for _ in range(2000):
            v=lambda:tuple(rng.uniform(-3,3) for _ in range(3))
            args=dict(a=m.Endpoint(v(),v(),v(),v()),b=m.Endpoint(v(),v(),v(),v()),internal_positions=[v()],internal_velocities=[v()])
            for law in ('legacy','taut_only_candidate'):
                r=self.run_port(**args,force_law=law)
                self.assertLess(abs(r['energy_residual_w']),1e-8)
                self.assertGreaterEqual(r['damping_power_w'],-1e-10)


if __name__=='__main__': unittest.main()
