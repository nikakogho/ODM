import copy,hashlib,unittest
from pathlib import Path
from scripts import compare_n10_supported_pneumatic as c


def fixture():
    frame=dict(time_s=.35,paid_length_m=1.,payload_down_m=1.1,payload_speed_m_s=.1,brake_heat_J=2.,chamber_pressure_Pa=1e5,
               reservoir_pressure_Pa=6e5,chamber_temperature_K=300.,reservoir_temperature_K=300.,pad_force_N=1000.,brake_torque_Nm=50.,energy_error_J=0.)
    path=Path(__file__)
    return dict(completed=True,failure=None,sources_unchanged=True,sources={str(path):hashlib.sha256(path.read_bytes()).hexdigest()},
                model={'pneumatic':{'braking_radius_m':.05}},initial_state={'drive':{}},exhaust_blocked=False,
                final_state={'drive':{'time':.35,'circuit':[0.]*10},'events':[]},frames=[frame])


class Tests(unittest.TestCase):
    def test_identity_and_changed_force_or_motion(self):
        row=fixture();self.assertTrue(c.compare(row,copy.deepcopy(row))['passed'])
        for key,change in (('payload_down_m',.001),('payload_speed_m_s',.01),('pad_force_N',100.)):
            other=copy.deepcopy(row);other['frames'][0][key]+=change
            self.assertFalse(c.compare(row,other)['passed'])

    def test_missing_history_mismatched_case_and_stale_source_rejected(self):
        row=fixture()
        for key,value in (('completed',False),('sources_unchanged',False),('exhaust_blocked',True),('frames',[]),('sources',{'missing.py':'x'})):
            other=copy.deepcopy(row);other[key]=value
            with self.assertRaises(ValueError):c.compare(row,other)

    def test_dense_protocol_retains_discontinuous_root_but_requires_right_side(self):
        row=fixture();row['comparison_protocol']='n10-pneumatic-dense-v1'
        row['samples']=[{**row['frames'][0],'time_s':i*.001,'kind':'sample'} for i in range(351)]
        row['frames']=[{**row['frames'][0],'kind':kind,'piston_position_m':-1e-19,'time_s':.06} for kind in ('before_brake_activation','after_brake_activation')]
        row['frames'][0]['pad_force_N']=5.
        other=copy.deepcopy(row);other['frames'][0]['pad_force_N']=0.;other['frames'][0]['piston_position_m']=1e-19
        report=c.compare(row,other);self.assertTrue(report['passed']);self.assertEqual(len(report['discontinuous_onset_diagnostics']),1)
        other['samples'][100]['pad_force_N']+=100.
        self.assertFalse(c.compare(row,other)['passed'])
        other=copy.deepcopy(row);other['frames'][1]['kind']='interval'
        with self.assertRaises(ValueError):c.compare(row,other)
        other=copy.deepcopy(row);other['samples'].pop()
        with self.assertRaises(ValueError):c.compare(row,other)


if __name__=='__main__':unittest.main()
