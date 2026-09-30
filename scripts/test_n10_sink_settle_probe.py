import unittest
from scripts import n10_sink_settle_probe as a


class Tests(unittest.TestCase):
    def rows(self):return [dict(time_s=2.3+i*.01,paid_length_m=1.4,paid_speed_m_s=0.,payload_speed_m_s=0.) for i in range(21)]
    def test_window_not_one_quiet_endpoint(self):
        r=self.rows();self.assertTrue(a.ready(r,1.4));r[5]['payload_speed_m_s']=.02;self.assertFalse(a.ready(r,1.4))
        self.assertFalse(a.ready(r[-1:],1.4));self.assertFalse(a.ready(r[1:],1.4))
    def test_gaps_bad_values_and_position_rejected(self):
        for key in ('gap','time','position','velocity'):
            r=self.rows()
            if key=='gap':r.pop(5)
            elif key=='time':r[5]['time_s']=float('nan')
            elif key=='position':r[5]['paid_length_m']=1.406
            else:r[5]['paid_speed_m_s']=float('inf')
            self.assertFalse(a.ready(r,1.4))


if __name__=='__main__':unittest.main()
