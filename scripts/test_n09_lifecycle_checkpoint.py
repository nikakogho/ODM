import json,unittest
from dataclasses import replace
from unittest.mock import patch
from scripts import n09_lifecycle_checkpoint as cp
from scripts.test_n09_direct_checkpoint import fixture


class Tests(unittest.TestCase):
    def context(self):
        c,m,e,s,fixed=fixture();s=replace(s,drive=replace(s.drive,isolated=False))
        control=dict(released=False,preload_checked=False,isolated=False,feed_force_N=1700.,moving_mass_kg=172.,initial_length_m=s.drive.q[6],travel_m=.05,position_gain_N_m=1000.,velocity_gain_N_s_m=900.)
        return (c,m,e,s,fixed,{},s,123.,control,[])

    @patch.object(cp.inner.a,'energy',return_value=123.)
    def test_complete_origin_and_control_survive_json(self,_):
        ctx=self.context();packet=cp.pack(ctx,1e-6);got,tol=cp.unpack(packet)
        self.assertEqual(got[:5],ctx[:5]);self.assertEqual(got[6:],ctx[6:]);self.assertEqual(tol,1e-6)

    @patch.object(cp.inner.a,'energy',return_value=123.)
    def test_corrupted_memory_or_numerics_rejected(self,_):
        packet=cp.pack(self.context(),1e-6)
        for defect in ('tolerance','source','origin','event','isolation'):
            obj=json.loads(packet);p=obj['payload']
            if defect=='tolerance':p['tolerance']=True
            elif defect=='source':p['sources']={}
            elif defect=='origin':p['origin']['drive']['time']=.1
            elif defect=='event':p['events']=[dict(event='preload_pass',time_s=1.)]
            else:p['events']=[dict(event='drive_isolated',time_s=0.)]
            obj['sha256']=cp.inner.a.restart.digest(p)
            with self.assertRaises(ValueError,msg=defect):cp.unpack(json.dumps(obj))


if __name__=='__main__':unittest.main()
