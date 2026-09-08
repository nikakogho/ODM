from dataclasses import replace
import unittest
import json
import numpy as np
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim import r13_sliding_traction as friction
from simulation.tests.test_r13_storage_chain import fixture


def offset_fixture(gravity=(0.,0.,0.),stretch=1.02):
    model,state=fixture(gravity,stretch)
    offset=np.array((.12,-.07,.04))
    model=replace(model,cable=replace(model.cable,capstan_offset=tuple(map(float,offset))),storage_offset=tuple(map(float,np.array(model.storage_offset)+offset)),numerical_backend='compiled')
    q=np.array(state.q); q[:3]+=offset; q[6:9]+=offset
    return model,m.consistent_state(model,q)


class MountOffsetTests(unittest.TestCase):
    def test_geometry_and_fixed_label_jacobian(self):
        model,state=offset_fixture(); q=np.array(state.q); q[9:12]=(.3,-.2,.4)
        base=replace(model.cable,capstan_offset=(0.,0.,0.)); rotation,j=m.spatial.rotation(q[9:12])
        for u in (0.,.37,1.):
            p,g,b,t,n=m.spatial.arc_point(model.cable,q[:15],u)
            old=m.spatial.arc_point(base,q[:15],u)
            np.testing.assert_allclose(p-old[0],rotation@model.cable.capstan_offset,atol=1e-15)
            np.testing.assert_array_equal(t,old[3]); np.testing.assert_array_equal(n,old[4])
            label=(1-u)*q[12]+u*q[13]
            for k in range(15):
                plus=q.copy(); minus=q.copy(); plus[k]+=1e-6; minus[k]-=1e-6
                up=(label-plus[12])/(plus[13]-plus[12]); um=(label-minus[12])/(minus[13]-minus[12])
                numeric=(m.spatial.arc_point(model.cable,plus[:15],up)[0]-m.spatial.arc_point(model.cable,minus[:15],um)[0])/2e-6
                np.testing.assert_allclose(numeric,b[:,k],atol=3e-9,rtol=1e-6)

    def test_material_continuity_and_power_conservation(self):
        model,start=offset_fixture(); rng=np.random.default_rng(13301)
        for _ in range(8):
            state=m.consistent_state(model,start.q,rng.normal(size=17)*.02)
            q=np.array(state.q); v=np.array(state.v)
            feed=m.feed_point(model,q,1.); arc=m.arc_point(model,q,0.)
            np.testing.assert_allclose(feed[0],arc[0],atol=1e-14)
            np.testing.assert_allclose(feed[2]@v,arc[2]@v,atol=1e-13)
            row=m.evaluate(model,state)
            self.assertGreater(np.linalg.eigvalsh(row['mass'])[0],0.)
            self.assertLess(abs(row['energy_rate']-row['constraint_power']),1e-10)
            self.assertLess(row['constraint_acceleration'],1e-9)
            reference=m.evaluate(replace(model,numerical_backend='reference'),state)
            np.testing.assert_allclose(row['acceleration'],reference['acceleration'],atol=2e-9,rtol=1e-9)

    def test_offset_freefall_and_invariant_relative_slip(self):
        model,state=offset_fixture((0.,0.,-9.81),.98)
        row=m.evaluate(model,state); expected=np.zeros(17); expected[[2,5,8]]=-9.81
        np.testing.assert_allclose(row['acceleration'],expected,atol=1e-9)
        original,s=fixture(); shifted,t=offset_fixture()
        a=friction.ports(original,s); b=friction.ports(shifted,t)
        for x,y in zip(a,b): np.testing.assert_array_equal(x['incidence'],y['incidence'])

    def test_time_refinement_energy_and_momenta(self):
        model,start=offset_fixture(); v=np.zeros(17); v[15]=-.03; v[16]=1.
        start=m.consistent_state(model,start.q,v); initial=m.evaluate(model,start)
        finals=[]
        for dt in (1e-5,5e-6):
            state=start
            for _ in range(round(1e-4/dt)): state=m.step(model,state,dt)
            row=m.evaluate(model,state); finals.append(state)
            self.assertLess(abs(row['energy']-state.work-state.constraint_work-initial['energy']),1e-8)
            for a,b in zip(initial['momenta'],row['momenta']): np.testing.assert_allclose(a,b,atol=1e-9,rtol=0)
        np.testing.assert_allclose(finals[0].q,finals[1].q,atol=1e-10,rtol=0)
        np.testing.assert_allclose(finals[0].v,finals[1].v,atol=1e-9,rtol=0)

    def test_invalid_offset(self):
        model,_=fixture()
        for offset in ((1.,2.),(0.,float('nan'),0.),(0.,0.,float('inf'))):
            with self.assertRaises(m.EnergyError): replace(model.cable,capstan_offset=offset)

    def test_world_restart_binds_mount_geometry(self):
        from simulation.src.odm_sim import r13_world_hybrid as world
        model,start=offset_fixture()
        state=world.State(world.world.from_chart(start))
        contact=world.hybrid.contact.Contact()
        snapshot=json.loads(json.dumps(world.snapshot(model,state,contact)))
        restored=world.restore(model,contact,snapshot)
        self.assertEqual(state,restored)
        changed=replace(model,cable=replace(model.cable,capstan_offset=(.13,-.07,.04)))
        with self.assertRaises(m.EnergyError): world.restore(changed,contact,snapshot)


if __name__=='__main__': unittest.main()
