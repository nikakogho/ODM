import copy,unittest
from scripts import compare_n10_service as a


class Tests(unittest.TestCase):
    def pair(self):
        samples=[dict(time_s=i*.01,energy_error_J=0.,gas=dict(reservoir_pressure_Pa=1e5,chamber_pressure_Pa=1e5),**{key:0. for key in a.LIMITS}) for i in range(301)]
        doc=dict(passed=True,failure=None,checks={'complete':True},duration_s=3.,samples=samples,frames=[dict(kind='initial',time_s=0.,energy_error_J=0.)],model={},initial={},travel_m=-.1,source_manifest={},tolerance=1e-7)
        other=copy.deepcopy(doc);other['tolerance']=1e-8;return doc,other
    def test_identical_synthetic_parser_fixture(self):
        x,y=self.pair();self.assertTrue(a.compare(x,y)['passed'])
    def test_failures_missing_samples_and_changed_models_rejected(self):
        for change in ('failed','samples','model','time'):
            x,y=self.pair()
            if change=='failed':y['passed']=False
            elif change=='samples':y['samples'].pop()
            elif change=='model':y['model']={'changed':True}
            else:y['samples'][1]['time_s']=.015
            with self.assertRaises(ValueError):a.compare(x,y)
    def test_physical_discrepancy_and_event_mismatch_remain_failures(self):
        x,y=self.pair();y['samples'][100]['payload_speed_m_s']=.002
        self.assertFalse(a.compare(x,y)['passed'])
        x,y=self.pair();y['frames'].append(dict(kind='brake_capacity',time_s=1.,energy_error_J=0.))
        result=a.compare(x,y);self.assertFalse(result['passed']);self.assertFalse(result['checks']['event_sequence'])
        x,y=self.pair();y['samples'][100]['gas']['chamber_pressure_Pa']=float('nan')
        with self.assertRaises(ValueError):a.compare(x,y)

    def test_nonfinite_metadata_cannot_bypass_gates(self):
        for kind in ('duration','sample_time','frame_time','sample_energy','frame_energy'):
            x,y=self.pair()
            if kind=='duration':y['duration_s']=float('nan')
            elif kind=='sample_time':y['samples'][0]['time_s']=float('nan')
            elif kind=='frame_time':y['frames'][0]['time_s']=float('nan')
            elif kind=='sample_energy':y['samples'][0]['energy_error_J']=float('nan')
            else:y['frames'][0]['energy_error_J']=float('nan')
            with self.assertRaises(ValueError):a.compare(x,y)


if __name__=='__main__':unittest.main()
