from dataclasses import replace
import json,unittest
from scripts import variational_restart as r
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference


class RestartTests(unittest.TestCase):
    def fixture(self):
        m=d.Model(w.Model(dry_mass=40.,person_mass=120.,ea=100.),d.electrical.from_inputs(reference()))
        env=e.Environment(m.mechanical,(e.Spring(e.Point('upper'),e.Point('person'),.25,1000.,10.,'tension'),))
        s=h.State(d.initial(m));s=h.step(m,s,1e-5,environment=env,clutch_capacity=10.,brake_capacity=10.,isolated=True)
        schedule=[dict(time=0.,request=0.,clutch_capacity=10.,brake_capacity=10.,isolated=True),dict(time=.1,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
        return m,env,s,schedule

    def test_roundtrip_and_next_step_exact(self):
        m,env,s,commands=self.fixture();energy=h.accounted(m,s)+env.potential(s.drive.q)
        m2,env2,s2,commands2,dt,energy2=r.unpack(json.dumps(r.pack(m,env,s,commands,dt=1e-5,energy_reference=energy)))
        self.assertEqual((m,env,s,commands,energy),(m2,env2,s2,commands2,energy2))
        self.assertEqual(h.step(m,s,dt,environment=env,clutch_capacity=10.,brake_capacity=10.),h.step(m2,s2,dt,environment=env2,clutch_capacity=10.,brake_capacity=10.))

    def test_integrity_sources_runtime_and_unknown_fields_rejected(self):
        m,env,s,commands=self.fixture();base=r.pack(m,env,s,commands,dt=1e-5,energy_reference=0.)
        for key,value in (('sources',{}),('runtime',{}),('parameter_status','measured'),('unknown',1)):
            obj=json.loads(json.dumps(base));obj['payload'][key]=value;obj['sha256']=r.digest(obj['payload'])
            with self.assertRaises(ValueError):r.unpack(json.dumps(obj))
        base['payload']['state']['drive']['time']=1.
        with self.assertRaises(ValueError):r.unpack(json.dumps(base))

    def test_schedule_missing_isolation_and_duplicate_json_rejected(self):
        m,env,s,commands=self.fixture();del commands[0]['isolated']
        with self.assertRaises(ValueError):r.pack(m,env,s,commands,dt=1e-5,energy_reference=0.)
        with self.assertRaises(ValueError):r.unpack('{"payload":{},"payload":{},"sha256":"x"}')

    def test_state_missing_heat_and_invalid_modes_rejected(self):
        m,env,s,commands=self.fixture();base=r.pack(m,env,s,commands,dt=1e-5,energy_reference=0.)
        for mutation in ('heat','modes'):
            obj=json.loads(json.dumps(base))
            if mutation=='heat':del obj['payload']['state']['drive']['environment_heat']
            else:obj['payload']['state']['modes']=[True,0]
            obj['sha256']=r.digest(obj['payload'])
            with self.assertRaises(ValueError):r.unpack(json.dumps(obj))

    def test_forged_mode_and_event_consistency_rejected(self):
        m,env,s,commands=self.fixture();base=r.pack(m,env,s,commands,dt=1e-5,energy_reference=0.)
        for mutation in ('mode','event'):
            obj=json.loads(json.dumps(base))
            if mutation=='mode':obj['payload']['state']['drive']['mode']='free'
            else:obj['payload']['state']['events']=[dict(time=False,bracket_end=0.,reason='zero_slip',before=[0,0],after=[0,0])]
            obj['sha256']=r.digest(obj['payload'])
            with self.assertRaises(ValueError):r.unpack(json.dumps(obj))


if __name__=='__main__':unittest.main()
