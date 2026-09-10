import unittest
import numpy as np
from scripts import cable_mesh_compare as c
from experiments import variational_winding as w


class MeshCompareTests(unittest.TestCase):
    def test_same_material_field_matches_across_meshes_and_lengths(self):
        output=[];labels=np.linspace(24.5,25.,17);gradient=np.array((1.01,.1,.02));speed=np.array((.2,.3,.4));u=.1
        for cells,length in ((2,1.),(4,.5)):
            m=w.Model(cells=cells);q,v=w.initial(m,length=length);q[:3]=gradient*(25-length)-np.asarray(m.outlet);v[:3]=speed-u*gradient;v[6]=u
            for i in range(cells):
                xi=(i+1)/cells;index=7+3*i;q[index:index+3]=gradient*(25-length+xi*length);v[index:index+3]=speed-(1-xi)*u*gradient
            x,velocity,tension=c.sample(m,q,v,labels);np.testing.assert_allclose(x,labels[:,None]*gradient,atol=1e-13);np.testing.assert_allclose(velocity,np.tile(speed,(len(labels),1)),atol=1e-13);output.append(tension)
        np.testing.assert_allclose(output[0],output[1],atol=1e-9)

    def test_undeployed_or_nonfinite_material_rejected(self):
        m=w.Model();q,v=w.initial(m)
        for labels in ((0.,),(float('nan'),),(26.,)):
            with self.assertRaises(ValueError):c.sample(m,q,v,labels)

    def test_partial_or_changed_source_results_not_mesh_evidence(self):
        with self.assertRaises(ValueError):c.compare([dict(completed_horizon=False)]*2)
        with self.assertRaises(ValueError):c.compare([dict(completed_horizon=True,source_unchanged=True,source_manifest={}),dict(completed_horizon=True,source_unchanged=True,source_manifest={'x':'y'})])


if __name__=='__main__':unittest.main()
