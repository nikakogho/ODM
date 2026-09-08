import copy
import json
import math
import unittest
from simulation.src.odm_sim import stage12a3_joined_cable as m


def make_run(n=16,count=200):
    def state(lo,hi):
        def x(s): return 1.03*s+.001*math.sin(math.pi*s)
        ds=(hi-lo)/n
        return m.a.State(lo,hi,tuple((x(lo+(i+1)*ds)-x(lo+i*ds))/ds for i in range(n)),(0.,)*n,x(lo))
    cuts=tuple(.5+.02*math.sin(2*math.pi*t/count) for t in range(count+1))
    return m.Joined.start(m.a.Material(),.0001,cuts,state(0,.5),state(.5,1))


class JoinedCableTests(unittest.TestCase):
    def test_both_spans_evolve_and_conserve(self):
        run=make_run(); initial=run
        for _ in range(200): run=run.advance()
        self.assertNotEqual(run.left.velocities,initial.left.velocities)
        self.assertNotEqual(run.right.velocities,initial.right.velocities)
        self.assertLess(run.maximum_mass_error,1e-12)
        self.assertLess(run.maximum_momentum_error,1e-12)
        self.assertLess(run.maximum_join_gap,1e-12)
        self.assertLess(run.maximum_interface_power_mismatch,1e-12)

    def test_restart_every_boundary(self):
        direct=make_run(count=40); resumed=direct
        for _ in range(40):
            direct=direct.advance()
            resumed=m.Joined.restore(json.loads(json.dumps(resumed.snapshot()))).advance()
            self.assertEqual(direct,resumed)

    def test_snapshot_source_corruption_rejected(self):
        snap=make_run().snapshot(); snap['payload']['sources']['fake.py']='no'
        # Even a recomputed payload checksum cannot bypass source compatibility.
        snap['sha256']=m.hashlib.sha256(m.encode(snap['payload']).encode()).hexdigest()
        with self.assertRaises(m.a.EnergyError): m.Joined.restore(snap)

    def test_snapshot_state_corruption_rejected(self):
        snap=make_run().snapshot(); snap['payload']['run']['tick']=10
        with self.assertRaises(m.a.EnergyError): m.Joined.restore(snap)

    def test_exhaustion_rejected_before_mutation(self):
        run=make_run(); snap=run.snapshot()
        with self.assertRaises(m.a.EnergyError): m.replace(run,cuts=(.5,1.))
        self.assertEqual(run.snapshot(),snap)

    def test_cfl_rejection_atomic(self):
        run=m.replace(make_run(),dt=1)
        old=run.snapshot()
        with self.assertRaises(m.a.EnergyError): run.advance()
        self.assertEqual(run.snapshot(),old)

    def test_completed_schedule_rejected(self):
        run=make_run(count=2)
        for _ in range(2): run=run.advance()
        with self.assertRaises(m.a.EnergyError): run.advance()

    def test_numerical_loss_not_hidden(self):
        run=make_run()
        for _ in range(200): run=run.advance()
        energy=sum(s.inventory(run.material)['energy'] for s in (run.left,run.right))
        self.assertAlmostEqual(run.initial_energy+run.energy_input-energy,run.numerical_defect,places=12)
        self.assertGreater(run.numerical_defect,0)

    def test_single_grid_equivalence_at_stationary_join(self):
        run=make_run(); run=m.replace(run,cuts=(.5,)*201)
        single=m.a.State(0,1,run.left.stretches+run.right.stretches,run.left.velocities+run.right.velocities,0)
        for _ in range(100):
            single,_=m.a.step(run.material,single,dt=run.dt,new_a=0,new_b=1,
                left_boundary=(single.stretches[0],-single.velocities[0]),right_boundary=(single.stretches[-1],-single.velocities[-1]))
            run=run.advance()
        self.assertEqual(single.stretches,run.left.stretches+run.right.stretches)
        self.assertEqual(single.velocities,run.left.velocities+run.right.velocities)


if __name__=='__main__': unittest.main()
