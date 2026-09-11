import unittest,copy
import numpy as np
from scripts import flux_drive_checkpoint as restart


class FluxCheckpointTests(unittest.TestCase):
    def test_complete_state_roundtrip_and_next_command_interval(self):
        m=restart.drive.Model();y=restart.drive.initial(m,speed=0.);rows=[dict(time=0.,duty=.1,connected=True,isolated=False,dump=False),dict(time=1e-5,duty=0.,connected=False,isolated=True,dump=False)];energy=restart.drive.evaluate(m,y)[1]['accounted']
        y,t,defect=restart.advance(m,y,0.,0.,rows,1e-5);doc=restart.pack(m,y,t,defect,energy,rows);restored=restart.unpack(restart.contract.canonical(doc))
        a=restart.advance(m,y,t,defect,rows,1e-5);b=restart.advance(restored[0],restored[1],restored[2],restored[3],restored[5],1e-5)
        np.testing.assert_array_equal(a[0],b[0]);self.assertEqual(a[1:],b[1:]);self.assertEqual(restored[4],energy)
        for fault in ('heat','time','source','field','state','scope'):
            bad=copy.deepcopy(doc);p=bad['payload']
            if fault=='heat':p['state'][-2]=-1.
            elif fault=='time':p['time']=-1.
            elif fault=='source':p['sources']={}
            elif fault=='field':p['invented']=1.
            elif fault=='state':p['state'].pop()
            else:p['scope']='validated hardware'
            bad['sha256']=restart.contract.digest(p)
            with self.subTest(fault=fault),self.assertRaises(ValueError):restart.unpack(restart.contract.canonical(bad))

    def test_command_crossing_cannot_be_silently_skipped(self):
        m=restart.drive.Model();y=restart.drive.initial(m);rows=[dict(time=0.,duty=0.,connected=True,isolated=False,dump=False),dict(time=5e-6,duty=0.,connected=False,isolated=True,dump=False)]
        with self.assertRaises(ValueError):restart.advance(m,y,0.,0.,rows,1e-5)
        with self.assertRaises(ValueError):restart.advance(m,y,-1.,0.,rows,1e-6)


if __name__=='__main__':unittest.main()
