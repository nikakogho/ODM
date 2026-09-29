import unittest
from dataclasses import replace,asdict
import numpy as np
from scripts import n09_supported_stress as stress


class Tests(unittest.TestCase):
    def test_initial_state_has_strict_json_restart_types(self):
        _,m,env,s,fixed,_,_=stress.fixture('stop',2)
        restored=stress.a.restart.restore(s,stress.artifact_json.normalize(asdict(s)))
        self.assertEqual(restored,s)

    def test_no_hidden_cable_node_guides_and_actual_receiver(self):
        _,m,env,s,fixed,_,caps=stress.fixture('stop',4)
        self.assertTrue(all(not 7<=i<7+3*m.mechanical.cells for i in fixed))
        self.assertEqual(caps,(120.,145.));self.assertEqual(env.springs[-1].stiffness,100000.)
        self.assertEqual(s.drive.v[1],-.5);self.assertEqual(s.drive.v[m.mechanical.size-7],-.5)
        self.assertEqual(s.drive.v[6],0.)

    def test_energy_scale_is_independent_of_gravity_datum(self):
        _,m,env,s,_,_,_=stress.fixture('stop',4);mm=m.mechanical;shift=np.array([0.,10.,0.]);q=np.array(s.drive.q)
        before=stress.initial_energy_scale(m,env,s);q[:3]+=shift;q[mm.size-8:mm.size-5]+=shift
        for i in range(mm.cells):q[7+3*i:10+3*i]+=shift
        def move(p):return replace(p,position=tuple(np.array(p.position)+shift)) if p.body=='world' else p
        springs=tuple(replace(sp,a=move(sp.a),b=move(sp.b)) for sp in env.springs)
        shifted=replace(s,drive=replace(s.drive,q=tuple(q)));other=replace(env,springs=springs)
        self.assertAlmostEqual(before,stress.initial_energy_scale(m,other,shifted),delta=1e-8)

    def test_brake_release_is_an_actual_capacity_change(self):
        _,m,env,s,_,_,caps=stress.fixture('brake_release',2)
        self.assertEqual(caps,(0.,0.));self.assertGreater(m.mechanical.person_mass,120.)


if __name__=='__main__':unittest.main()
