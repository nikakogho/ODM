import unittest,json
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import twin_articulated_inputs as inputs,test_twin_articulated_drive as fixture


class UnequalTests(unittest.TestCase):
    def model(self):
        m=fixture.ArticulatedDriveTests().model();base=m.mechanical.cable.mechanical
        second=replace(base,cells=3,ea=300.,density=.025,diameter=.006,width=.06,core_radius=.04,total_length=30.,hook_mass=.3,drum_center=(.1,0.,.1),axis=(1.,0.,0.))
        cable=inputs.d.body.twin.Model(base,((.2,.1,.2),(-.3,.2,-.2)),(base,second))
        return replace(m,mechanical=replace(m.mechanical,cable=cable))

    def test_independent_geometry_inventory_and_once_only_body(self):
        m=self.model();cable=m.mechanical.cable;s=inputs.d.initial(m);q=np.asarray(s.q);v=np.zeros(len(q));velocity=np.array((.1,.2,-.1));v[:3]=velocity
        for i in (0,1):
            index=cable.indices(i);n=cable.component(i).cells
            for j in range(n):v[index[7+3*j:10+3*j]]=velocity
            hook,_=inputs.c.hook(m,inputs.c.State(inputs.c.h.State(s)),i)
            np.testing.assert_allclose(hook,q[index[7+3*(n-1):10+3*(n-1)]])
        v[cable.size:cable.size+3]=velocity
        total=160.+sum(cable.component(i).density*cable.component(i).total_length+cable.component(i).hook_mass for i in (0,1))
        self.assertAlmostEqual(.5*v@inputs.d.body.mass(m.mechanical,q)@v,.5*total*(velocity@velocity),places=12)
        self.assertEqual(set(cable.indices(0))&set(cable.indices(1)),set(range(6)))
        with self.assertRaises(ValueError):replace(cable,line_models=(cable.line_models[0],replace(cable.line_models[1],dry_mass=41.)))

    def test_current_hybrid_refinement_and_complete_input(self):
        m=self.model();s=inputs.c.h.State(inputs.d.initial(m));energy=inputs.c.h.accounted(m,s);ends=[]
        for dt,count in ((1e-5,5),(5e-6,10)):
            end=s
            for _ in range(count):end=inputs.c.h.step(m,end,dt,requests=(-10.,20.),clutch_capacities=(.1,.2))
            self.assertLess(abs(inputs.c.h.accounted(m,end)-energy),1e-7);ends.append(end)
        np.testing.assert_allclose(ends[0].drive.v,ends[1].drive.v,atol=1e-8,rtol=0.)
        receivers=(inputs.c.Receiver(),inputs.c.Receiver());commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=False)]
        doc=inputs.document(m,receivers,inputs.c.State(s),commands,1e-5,.001,'unequal reference')
        restored,_,_,_=inputs.parse(inputs.common.canonical(doc).encode());self.assertEqual(restored,m)
        packet=inputs.restart.nested.pack(m,ends[0],commands,1e-5,energy)
        recovered,*_=inputs.restart.nested.unpack(m,inputs.common.canonical(packet));self.assertEqual(recovered,ends[0])

    def test_version_one_inputs_remain_readable(self):
        raw=Path('work/r26-articulated-eight-v1/capture/input.json').read_bytes()
        m,_,_,doc=inputs.parse(raw);self.assertEqual(doc['schema'],'articulated-dual-scenario-v1');self.assertIsNone(m.mechanical.cable.line_models)


if __name__=='__main__':unittest.main()
