import copy,unittest
from scripts import receiver_start_quality as quality


def stub():
    # Synthetic array-layout witness, explicitly not a physics trajectory.
    cells=2;drive=48;p=6;initial=[0.]*(drive+2*p+2);y=initial.copy();y[drive+1]=.001;y[drive+p+1]=.02
    return dict(cells=cells,model={'base':{'drive':{'mechanical':{'cells':cells}},'person':{'segments':[{}]}}},initial=initial,samples=[dict(time=.1,physical=y,person_q=y[drive:drive+p],person_v=y[drive+p:drive+2*p],receiver_heat=0.)])


class StartupQualityTests(unittest.TestCase):
    def test_stopped_person_does_not_hide_moving_carrier_terminal_or_reel(self):
        case=stub();case['duration']=.7;row=case['samples'][0];row['time']=.7
        row['physical'][55]=0.;row['person_v'][1]=0.
        self.assertTrue(quality.inspect(case)['passed'])
        for index in (9,21,15):
            bad=copy.deepcopy(case);bad['samples'][0]['physical'][index]=.002
            self.assertFalse(quality.inspect(bad)['passed'])

    def test_positive_motion_and_stationary_negative_control(self):
        case=stub();self.assertTrue(quality.inspect(case)['passed']);row=case['samples'][0];row['physical']=case['initial'].copy();row['person_q']=[0.]*6;row['person_v']=[0.]*6
        self.assertFalse(quality.inspect(case)['passed'])

    def test_truncated_corrupt_and_detached_observations_rejected(self):
        for kind in ('empty','time','layout','nan','metadata'):
            case=stub();row=case['samples'][0]
            if kind=='empty':case['samples']=[]
            elif kind=='time':row['time']=.09
            elif kind=='layout':row['physical'].pop()
            elif kind=='nan':row['physical'][0]=float('nan')
            else:row['person_q'][1]=0.
            with self.assertRaises(ValueError):quality.inspect(case)


if __name__=='__main__':unittest.main()
