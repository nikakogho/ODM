import copy,unittest
from scripts.n09_compare import compare


def fixture():
    sample=dict(endpoint_position_m=[8.,0.,0.],endpoint_velocity_m_s=[.5,0.,0.],paid_length_m=8.,material_rate_m_s=.5,
        endpoint_cable_force_N=[20.,0.,0.],node_position_m=[[0.,0.,0.],[8.,0.,0.]],node_mesh_velocity_m_s=[[0.,0.,0.],[.5,0.,0.]])
    return dict(completed=True,passed=True,sources_unchanged=True,sources={'dummy':'same'},config={'cable':{'cells':1}},kind='straight_payout',duration_s=.2,
        cells=1,peak_endpoint_cable_force_N=20.,samples=[dict(sample,time_s=t) for t in (0.,.1,.2)],solver={'events':{'reversal':[],'capacity_boundary':[],'empty_boundary':[]}})


class Tests(unittest.TestCase):
    def test_identical_passes(self):self.assertTrue(compare(fixture(),fixture())['passed'])

    def test_real_force_velocity_and_event_changes_fail(self):
        for key,value in (('endpoint_cable_force_N',[30.,0.,0.]),('endpoint_velocity_m_s',[.506,0.,0.])):
            a=fixture();b=copy.deepcopy(a);b['samples'][1][key]=value;self.assertFalse(compare(a,b)['passed'])
        a=fixture();b=copy.deepcopy(a);b['solver']['events']['reversal']=[.05];self.assertFalse(compare(a,b)['passed'])

    def test_incomplete_stale_or_different_physics_refused(self):
        for key in ('completed','passed','sources_unchanged'):
            a=fixture();b=copy.deepcopy(a);b[key]=False
            with self.assertRaises(ValueError):compare(a,b)
        a=fixture();b=copy.deepcopy(a);b['config']['cable']['ea']=1
        with self.assertRaises(ValueError):compare(a,b)
        a=fixture();b=copy.deepcopy(a);b['constitutive']={'strain_viscosity_N_s':20.}
        with self.assertRaises(ValueError):compare(a,b)

    def test_duplicate_clock_refused_even_if_shared(self):
        a=fixture();a['samples'][1]['time_s']=0.
        with self.assertRaises(ValueError):compare(a,a)


if __name__=='__main__':unittest.main()
