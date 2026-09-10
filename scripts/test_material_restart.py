"""Full serialized capture/miss event continuation, distinct from copy tests."""
from dataclasses import replace
import unittest
import numpy as np
from work.material_runtime import contract as c,controller
from simulation.src.odm_sim.r30_winding_inputs import reference


class SerializedEventTests(unittest.TestCase):
    def test_capture_and_miss_across_serialized_event_boundaries(self):
        for transverse,expected in ((0.,True),(.1,False)):
            w=c.world;m=w.drive.Model(w.drive.mechanical.Model(cells=4),w.drive.electrical.from_inputs(reference()),'compiled')
            e=w.Environment(receiver_x=.6);s=w.initial(e,m);y=np.asarray(s.drive.mechanical);n=4
            y[6]=.59999;y[8:8+3*n].reshape(n,3)[:,0]=np.linspace(0.,.59999,n+1)[1:]
            y[8:8+3*n].reshape(n,3)[:,1]=transverse
            y[8+3*n:8+6*n].reshape(n,3)[:,0]=1.
            s=replace(s,drive=replace(s.drive,mechanical=tuple(map(float,y))))
            data=c.inputs(e,m,controller.Parameters(),'Synthetic event-boundary verification state')
            _,ee,mm,_,ss,_=c.loads(c.dumps(data,s,controller.State()))
            end=w.step(e,m,s,2e-5,isolated=True)
            self.assertEqual(end,w.step(ee,mm,ss,2e-5,isolated=True));self.assertEqual(end.captured,expected)
            _,ee,mm,_,ss,_=c.loads(c.dumps(data,end,controller.State()))
            self.assertEqual(w.step(e,m,end,1e-5),w.step(ee,mm,ss,1e-5))


if __name__=='__main__':unittest.main()
