import json,unittest
from dataclasses import replace
from scripts import n09_routed_checkpoint as r
from work.n09_route_development import supported_initial as initial


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c,cls.m,cls.e,cls.s,cls.fixed,_=initial.fixture(16,open_frame=True)
        cls.control=dict(feed_force_N=-1600.,released=False,moving_mass_kg=cls.m.mechanical.dry_mass+cls.m.mechanical.person_mass,
            initial_length_m=cls.s.drive.q[6],travel_m=.05,position_gain_N_m=1000.,velocity_gain_N_s_m=900.,preload_checked=False,isolated=False)

    def snapshot(self):
        # Synthetic nonzero ledger entries test preservation, not a trajectory.
        s=replace(self.s,drive=replace(self.s.drive,isolated=False,brake_heat=.123,environment_heat=.456),projection_work=.012)
        return r.pack(self.c,self.m,self.e,s,self.fixed,self.control,12345.678)

    def resigned(self,obj):
        obj['sha256']=r.a.restart.digest(obj['payload']);return r.a.restart.canonical(obj)

    def test_all_physical_ledger_and_support_values_roundtrip(self):
        encoded=self.snapshot();c,m,e,s,fixed,control,base,_=r.unpack(encoded)
        self.assertEqual(c,r.artifact_json.normalize(self.c));self.assertEqual(m,self.m);self.assertEqual(e,self.e);self.assertEqual(fixed,self.fixed)
        self.assertEqual(control,self.control);self.assertEqual(base,12345.678)
        self.assertEqual(s.drive.brake_heat,.123);self.assertEqual(s.drive.environment_heat,.456);self.assertEqual(s.projection_work,.012)
        self.assertEqual(r.pack(c,m,e,s,fixed,control,base),encoded)

    def test_integrity_sources_model_support_and_phase_reject(self):
        encoded=self.snapshot();obj=json.loads(encoded);obj['payload']['energy_reference_J']=0.
        with self.assertRaises(ValueError):r.unpack(r.a.restart.canonical(obj))
        changes=[lambda p:p['sources'].update({'foreign':'x'}),lambda p:p['model']['mechanical'].update({'dry_mass':1.}),
            lambda p:p['fixed'].pop(),lambda p:p['controller'].update({'released':True}),
            lambda p:p['environment']['base']['springs'][0].update({'rest':.01})]
        for change in changes:
            obj=json.loads(encoded);change(obj['payload'])
            with self.assertRaises(ValueError):r.unpack(self.resigned(obj))

    def test_failed_trajectory_cannot_be_promoted_to_restart_receipt(self):
        with self.assertRaises(ValueError):r.from_completed_run({'completed':False})


if __name__=='__main__':unittest.main()
