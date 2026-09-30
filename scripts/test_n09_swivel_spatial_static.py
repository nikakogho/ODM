import copy,unittest
import numpy as np
from work import n09_swivel_spatial_static as screen


class Tests(unittest.TestCase):
    def row(self,n):
        x=np.linspace(0,1,n+1)
        return dict(equipment=[0,0,0],person=[0,-1,0],hook=[0,1,0],yaw=.1,guide_force=[0,1700,0],receiver=[0,1700,0],material_knots=x.tolist(),nodes=np.column_stack((0*x[1:],x[1:],0*x[1:])).tolist())
    def test_common_material_stations_not_node_numbers(self):
        r=screen.compare(self.row(8),self.row(16))
        self.assertTrue(r['passed']);self.assertEqual(r['internal_shape_max_m'],0.)
    def test_physical_output_discrepancy_rejected(self):
        a=self.row(8);b=self.row(16);b['person'][0]=.003
        self.assertFalse(screen.compare(a,b)['passed'])
        b=self.row(16);b['guide_force'][0]=20.
        self.assertFalse(screen.compare(a,b)['passed'])
    def test_internal_shape_is_reported_not_silently_qualified(self):
        a=self.row(8);b=self.row(16);b['nodes'][7][0]=.01
        r=screen.compare(a,b)
        self.assertTrue(r['passed']);self.assertAlmostEqual(r['internal_shape_max_m'],.01)


if __name__=='__main__':unittest.main()
