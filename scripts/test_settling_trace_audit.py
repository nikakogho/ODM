import copy,unittest
import numpy as np
from scripts import settling_trace_audit as audit


def sample():
    y=np.zeros(36+6*2+18+2);speeds=dict(person=0.,equipment=0.,terminal=0.,payout=0.)
    return dict(cells=2,initial=y.tolist(),samples=[dict(time=.72+.02*i,physical=y.tolist(),speeds=speeds.copy()) for i in range(40)])


class Tests(unittest.TestCase):
    def test_quiet(self):
        r=audit.inspect(sample());self.assertTrue(r['sampled_tail_quiet']);self.assertFalse(r['continuous_dwell_proven'])
    def test_each_hidden_component(self):
        for index,key in ((57,'person'),(9,'equipment'),(21,'terminal'),(15,'payout')):
            data=sample();data['samples'][-2]['physical'][index]=.002;data['samples'][-2]['speeds'][key]=.002
            self.assertFalse(audit.inspect(data)['sampled_tail_quiet'])
    def test_missing_clock_and_corrupt_metadata(self):
        for change in ('missing','clock','metadata','nan'):
            data=sample()
            if change=='missing':data['samples'].pop(4)
            if change=='clock':data['samples'][4]['time']=data['samples'][3]['time']
            if change=='metadata':data['samples'][-1]['speeds']['person']=1.
            if change=='nan':data['samples'][3]['physical'][2]=float('nan')
            with self.assertRaises(ValueError):audit.inspect(data)
    def test_heat_reset(self):
        data=sample();data['samples'][0]['physical'][-1]=1.
        with self.assertRaises(ValueError):audit.inspect(data)
    def test_boundary_is_not_less_than_limit(self):
        data=sample();data['samples'][-1]['physical'][15]=.001;data['samples'][-1]['speeds']['payout']=.001
        self.assertFalse(audit.inspect(data)['sampled_tail_quiet'])


if __name__=='__main__':unittest.main()
