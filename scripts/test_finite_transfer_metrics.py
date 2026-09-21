import copy,unittest
from dataclasses import replace
import numpy as np
from scripts import finite_transfer_metrics as metrics,supported_carrier_person as fixture
from scripts.compare_finite_transfer import collect


class Tests(unittest.TestCase):
    def test_constant_fields_recover_across_meshes(self):
        a,y,_,_=fixture.initial(2);y=np.r_[y,0.]
        # Do not compare two separately preloaded equilibria: their gravity
        # profiles are not a constant-field sampling oracle.
        y[24:30]=np.tile([0.,1.001,0.],2);y[30:36]=np.tile([.01,.02,.03],2)
        fine=replace(a.drive.mechanical,cells=4)
        z=np.r_[y[:24],np.tile(y[24:27],4),np.tile(y[30:33],4),y[36:]]
        error=metrics.compare_states(a.drive.mechanical,y,fine,z)
        self.assertLess(max(error.values()),1e-8)
    def test_hidden_person_component_is_measured(self):
        a,y,_,_=fixture.initial(2);y=np.r_[y,0.];z=y.copy();z[a.drive_size+9]=.002
        error=metrics.compare_states(a.drive.mechanical,y,a.drive.mechanical,z)
        self.assertEqual(error['translation_rate_m_s'],.002)
        self.assertGreater(error['translation_rate_m_s'],metrics.LIMITS['translation_rate_m_s'])

    def test_temporal_cell_averages_do_not_jump_at_sampling_boundaries(self):
        a,y,_,_=fixture.initial(2);y=np.r_[y,0.]
        y[24:30]=[0.,1.001,0.,0.,1.002,0.]
        y[30:36]=[.1,0.,0.,.2,0.,0.]
        z=y.copy();z[6]+=1e-13
        error=metrics.compare_temporal_states(a.drive.mechanical,y,z)
        self.assertEqual(error['cable_material_velocity_m_s'],0.)
        self.assertEqual(error['cable_tension_N'],0.)
        self.assertGreater(error['position_m'],0.)

    def test_temporal_metric_detects_actual_changed_cell_values(self):
        a,y,_,_=fixture.initial(2);y=np.r_[y,0.];z=y.copy()
        z[31]+=.02;z[25]+=.00001
        error=metrics.compare_temporal_states(a.drive.mechanical,y,z)
        self.assertAlmostEqual(error['cable_material_velocity_m_s'],.02)
        self.assertAlmostEqual(error['cable_tension_N'],25.,places=7)
    def test_nonfinite_state_and_outside_material_rejected(self):
        a,y,_,_=fixture.initial(2);y=np.r_[y,0.];z=y.copy();z[0]=float('nan')
        with self.assertRaises(ValueError):metrics.compare_states(a.drive.mechanical,y,a.drive.mechanical,z)
        with self.assertRaises(ValueError):metrics.cable_sample(a.drive.mechanical,y,np.array([-1.]))
        for length in (0.,-1.,a.drive.mechanical.carrier.total_length):
            z=y.copy();z[6]=length
            with self.assertRaises(ValueError):metrics.compare_states(a.drive.mechanical,y,a.drive.mechanical,z)
    def chain(self):
        brake=dict(samples=[dict(time=1.55,physical=[1.])],events=[],projection_work=0.)
        unload=dict(initial=[1.],steps=[dict(time=1.555,physical=[1.5]),dict(time=1.7,physical=[2.])],events=[dict(kind='command',time=1.55)],numerical_defect=.001,projection_work=0.)
        hold=dict(initial=dict(physical=[2.],time=1.7,numerical_defect=.001,projection_work=0.,events=copy.deepcopy(unload['events'])),samples=[dict(time=1.7,physical=[2.])])
        return brake,unload,hold
    def test_collector_preserves_duplicate_boundary_observations(self):
        self.assertEqual(len(collect(*self.chain())),4)
    def test_collector_rejects_state_clock_and_ledger_jumps(self):
        for key in ('state','clock','ledger','history','command'):
            a,b,c=self.chain()
            if key=='state':b['initial']=[0.]
            if key=='clock':b['steps'][0]['time']=0.
            if key=='ledger':c['initial']['numerical_defect']=0.
            if key=='history':c['initial']['events']=[]
            if key=='command':b['events'][-1]['kind']='zero_slip';c['initial']['events']=copy.deepcopy(b['events'])
            with self.assertRaises(ValueError):collect(a,b,c)


if __name__=='__main__':unittest.main()
