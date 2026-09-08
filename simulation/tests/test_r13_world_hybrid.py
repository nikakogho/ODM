from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_world_hybrid as m
from simulation.scripts.run_r13d_hybrid import fixture


class WorldHybridTests(unittest.TestCase):
    def test_constant_callback_exact_legacy_and_world_force_covariance(self):
        model,start,config,force=fixture(); dt=2e-6
        a=m.hybrid.step(model,start,dt,config,force)
        b=m.hybrid.step(model,start,dt,config,lambda s: force)
        self.assertEqual(a,b)
        world=replace(start,mechanical=m.world.from_chart(start.mechanical))
        c=m.step(model,world,dt,config,force)
        expected=m.world.from_chart(a.mechanical)
        np.testing.assert_allclose(c.mechanical.q,expected.q,atol=1e-12,rtol=1e-12)
        np.testing.assert_allclose(c.mechanical.v,expected.v,atol=1e-10,rtol=1e-9)
        self.assertAlmostEqual(c.friction_heat,a.friction_heat,places=13)

    def test_restart_exact_arbitrary_pose_and_stage_force_callback(self):
        model,start,config,force=fixture(); state=replace(start,mechanical=m.world.from_chart(start.mechanical))
        q=np.array(state.mechanical.q); quat=m.world.body.quat_from_axis_angle((1.,2.,3.),3.1416)
        r=np.array(m.world.body.quat_matrix(quat)); offset=np.array((1.,2.,3.))
        for k in (0,3,6): q[k:k+3]=offset+r@q[k:k+3]; force[k:k+3]=r@force[k:k+3]
        q[9:13]=quat; force[9:12]=r@force[9:12]
        state=replace(state,mechanical=replace(state.mechanical,q=tuple(map(float,q))))
        seen=[]
        def command(s):
            seen.append(s.time)
            result=force.copy(); result[9:12]+=(.01,-.02,.03)
            return result
        a=m.step(model,state,2e-6,config,command)
        saved=json.loads(json.dumps(m.snapshot(model,a,config)))
        restored=m.restore(model,config,saved); self.assertEqual(a,restored)
        self.assertEqual(m.step(model,a,2e-6,config,command),m.step(model,restored,2e-6,config,command))
        self.assertTrue(any(0<t<2e-6 for t in seen))
        saved['state']['mechanical']['v'][14]+=.1
        with self.assertRaises(m.world.EnergyError): m.restore(model,config,saved)


if __name__=='__main__': unittest.main()
