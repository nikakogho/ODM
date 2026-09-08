import unittest
from dataclasses import replace
import json
from simulation.tests.test_r13_static_traction import prepared
from simulation.src.odm_sim import r13_hybrid_restart as m


class HybridRestartTests(unittest.TestCase):
    def test_full_json_roundtrip_and_following_command_change_are_exact(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        config=m.hybrid.contact.Contact(mu_static=.5,brake_torque=.1)
        state=m.hybrid.step(model,m.hybrid.State(s),1e-5,config,force)
        restored=m.restore(model,config,json.loads(json.dumps(m.snapshot(model,state,config))))
        self.assertEqual(state,restored)
        changed=replace(config,brake_torque=0.)
        self.assertEqual(m.hybrid.step(model,state,1e-5,changed,force),m.hybrid.step(model,restored,1e-5,changed,force))

    def test_tampering_and_configuration_changes_are_rejected(self):
        model,s,force=prepared(); config=m.hybrid.contact.Contact(); state=m.hybrid.State(s)
        snap=json.loads(json.dumps(m.snapshot(model,state,config))); snap['state']['friction_heat']=1.
        with self.assertRaisesRegex(m.EnergyError,'integrity'): m.restore(model,config,snap)
        snap=m.snapshot(model,state,config)
        with self.assertRaisesRegex(m.EnergyError,'source/configuration'): m.restore(model,replace(config,brake_torque=.2),snap)
        snap=json.loads(json.dumps(snap)); snap['sources']['scipy']='wrong'; snap['integrity']=m.digest({k:v for k,v in snap.items() if k!='integrity'})
        with self.assertRaisesRegex(m.EnergyError,'source/configuration'): m.restore(model,config,snap)

    def test_future_event_bracket_is_not_accepted_as_completed_history(self):
        model,s,force=prepared(); config=m.hybrid.contact.Contact()
        event={'time':0.,'bracket_end':1.,'reason':'zero_slip','before':(1,1,1,1,1),'after':(0,0,0,0,0)}
        with self.assertRaisesRegex(m.EnergyError,'event clock'): m.snapshot(model,m.hybrid.State(s,events=(event,)),config)


if __name__=='__main__': unittest.main()
