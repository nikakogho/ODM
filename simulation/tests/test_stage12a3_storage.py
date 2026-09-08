import copy
import json
import random
import unittest
from simulation.src.odm_sim import stage12a3_storage as m


class StorageTests(unittest.TestCase):
    def book(self,ds=.1,n=10):
        return m.MaterialBook(ds,tuple(m.t.Cell.uniform(ds,(i,1,0),ds*i) for i in range(n)),0.,ds*n)

    def assertVector(self,a,b,tol=1e-10):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b): self.assertAlmostEqual(x,y,delta=tol)

    def test_full_empty_and_fractional_span(self):
        b=self.book(); self.assertVector(b.partitions()['active'],m.t.totals(b.cells))
        empty,_=b.move_cuts(.5,.5); self.assertEqual(empty.partitions()['active'],(0.,)*6)
        half,_=b.move_cuts(.025,.075)
        self.assertVector(half.partitions()['active'],tuple(.5*x for x in b.cells[0].values))

    def test_partition_conservation_random_cuts(self):
        rng=random.Random(913); b=self.book()
        for _ in range(1000):
            a,z=sorted((rng.random(),rng.random())); new,f=b.move_cuts(a,z)
            self.assertVector(tuple(sum(v[k] for v in new.partitions().values()) for k in range(6)),m.t.totals(b.cells))
            self.assertVector(tuple(sum(v[k] for v in f.values()) for k in range(6)),(0.,)*6)

    def test_reversal_returns_exact_material_state(self):
        b=self.book(); current=b
        for a,z in ((.2,.8),(.001,.987),(.5,.5),(0,1)): current,_=current.move_cuts(a,z)
        self.assertEqual(current,b)
        self.assertEqual(current.snapshot(),b.snapshot())

    def test_boundary_crossings_do_not_mix_parcels(self):
        b=self.book(); cells=b.cells
        for end in (.099999999,.1,.100000001,.9):
            b,_=b.move_cuts(0,end); self.assertIs(b.cells,cells)
        self.assertTrue(all(abs(c.unresolved_kinetic)<1e-14 for c in cells))

    def test_restart_matches_continuation_exactly(self):
        b,_=self.book().move_cuts(.12,.87)
        resumed=m.MaterialBook.restore(json.loads(json.dumps(b.snapshot())))
        for a,z in ((.2,.3),(0,1),(.25,.99)):
            b,f=b.move_cuts(a,z); resumed,g=resumed.move_cuts(a,z)
            self.assertEqual(f,g); self.assertEqual(b.snapshot(),resumed.snapshot())

    def test_corruption_and_extra_fields_rejected(self):
        original=self.book().snapshot()
        for field in ('ds','active_start','version'):
            s=copy.deepcopy(original); s['payload'][field]=999
            with self.assertRaises(m.t.p.EnergyError): m.MaterialBook.restore(s)
        s=copy.deepcopy(original); s['ignored']='no'
        with self.assertRaises(m.t.p.EnergyError): m.MaterialBook.restore(s)

    def test_overpayout_rejected_atomically(self):
        b=self.book(); snap=b.snapshot()
        for a,z in ((0,1.00001),(-.1,.5),(.7,.6),(0,float('nan'))):
            with self.assertRaises(m.t.p.EnergyError): b.move_cuts(a,z)
            self.assertEqual(b.snapshot(),snap)

    def test_no_cut_motion_exact(self):
        b=self.book(); new,f=b.move_cuts(b.active_start,b.active_end)
        self.assertEqual(new,b)
        self.assertTrue(all(v==(0.,)*6 for v in f.values()))

    def test_uniform_refinement_invariance(self):
        rows=[]
        for n in (4,16,64):
            b=m.MaterialBook(1/n,(m.t.Cell.uniform(2/n,(1,2,3),3/n),)*n,.123,.876)
            rows.append(b.partitions()['active'])
        for row in rows: self.assertVector(row,rows[0])

    def test_inventory_is_not_reel_energy_model(self):
        b=self.book(); a,_=b.move_cuts(0,.2); z,_=b.move_cuts(0,.8)
        self.assertEqual(a.cells,z.cells)
        # Classification alone changes neither velocity nor material strain.
        self.assertEqual(m.t.totals(a.cells),m.t.totals(z.cells))


if __name__=='__main__': unittest.main()
