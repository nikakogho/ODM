import copy,unittest
from scripts import n09_assembly_compare as c


def fixture():
    frames=[dict(time_s=t,q=[0.]*27,v=[0.]*27,circuit=[0.],energy_error_J=0.,
        outputs={k:100. for k in ('receiver_force_N','strap_0_force_N','strap_1_force_N')}) for t in (0.,.01,.02)]
    for frame in frames:
        for key in list(frame['outputs']):frame['outputs'][key.replace('_N','_vector_N')]=[0.,100.,0.]
    return dict(completed=True,conservation_pass=True,sources_unchanged=True,duration_s=.02,accepted_end_s=.02,
        kind='stop',ea_N=250000.,viscosity_N_s=20.,sources={'x':'abc'},input={'input':{'cable':{'cells':4}}},
        frames=frames,events=[],peaks=frames[0]['outputs'].copy(),energy_gate_J=1e-5)


class Tests(unittest.TestCase):
    def test_identical_and_changed_mesh_metadata(self):
        a=fixture();b=copy.deepcopy(a);b['input']['input']['cable']['cells']=8
        self.assertTrue(c.compare(a,b)['passed'])

    def test_failures_not_hidden_by_matching_peak(self):
        a=fixture();b=copy.deepcopy(a);b['frames'][1]['outputs']['receiver_force_N']+=10.
        self.assertFalse(c.compare(a,b)['passed'])
        b=copy.deepcopy(a);b['frames'][1]['v'][-7]=.006
        self.assertFalse(c.compare(a,b)['passed'])

    def test_vector_distance_not_componentwise(self):
        a=fixture();b=copy.deepcopy(a);b['frames'][1]['q'][:3]=[.0015]*3
        self.assertFalse(c.compare(a,b)['passed'])

    def test_force_direction_cannot_hide_behind_matching_magnitude(self):
        a=fixture();b=copy.deepcopy(a)
        b['frames'][1]['outputs']['receiver_force_vector_N']=[100.,0.,0.]
        r=c.compare(a,b)
        self.assertTrue(r['metrics']['receiver_force_N']['pass_'])
        self.assertFalse(r['metrics']['receiver_force_vector_N']['pass_']);self.assertFalse(r['passed'])
        b=copy.deepcopy(a);del b['frames'][1]['outputs']['receiver_force_vector_N']
        with self.assertRaisesRegex(ValueError,'Full force vectors'):c.compare(a,b)
        b=copy.deepcopy(a);b['frames'][1]['outputs']['receiver_force_vector_N'][0]=float('nan')
        with self.assertRaisesRegex(ValueError,'Finite'):c.compare(a,b)

    def test_incomplete_stale_physics_and_missing_clock_rejected(self):
        a=fixture()
        for key,value in (('completed',False),('sources_unchanged',False),('conservation_pass',False),('ea_N',2.),('sources',{})):
            b=copy.deepcopy(a);b[key]=value
            with self.assertRaises(ValueError):c.compare(a,b)
        b=copy.deepcopy(a);b['frames'].pop(1)
        with self.assertRaises(ValueError):c.compare(a,b)

    def test_events_and_sampled_energy_fail_closed(self):
        a=fixture();b=copy.deepcopy(a);b['events']=[{'name':'brake_capacity','time_s':.015}]
        self.assertFalse(c.compare(a,b)['passed'])
        b=copy.deepcopy(a);b['frames'][1]['energy_error_J']=.01
        self.assertFalse(c.compare(a,b)['passed'])


if __name__=='__main__':unittest.main()
