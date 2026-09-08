from dataclasses import replace
from pathlib import Path
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_body_cable as m
ROOT=Path(__file__).resolve().parents[1]


def fixture(mounted=False):
    b=m.body.load_stage08a_scenario(ROOT/'scenarios/stage_08a_multibody_3d.json')
    y=m.body.initial_state(b,b.cases[0]); kin=m.body._kinematics(b,y); origin=np.asarray(kin['pu'])
    if mounted:
        guide=m.cable.Guide(center=(.2,0.,0.),quadrature_order=8,stiffness=1000.)
        mounts=(m.MountedGuide(guide),); connectors=()
        points=tuple(tuple(map(float,origin+np.array((.1+.2*i/8,.05,0.)))) for i in range(9))
        length=.19
    else:
        mounts=(); connectors=(m.Connector(local=(0.,0.,0.),rest_length=.01),)
        points=tuple(tuple(map(float,origin+np.array((.02+.2*i/8,0.,0.)))) for i in range(9))
        length=.19
    c=m.cable.Model(cells=8,gravity=(0.,0.,0.),bending_stiffness=0.)
    model=m.Model(b,c,connectors,mounts,False)
    return model,m.State(y,m.cable.State(0.,length,points,((0.,0.,0.),)*9,impulse=(0.,0.,0.)))


def momentum(model,s):
    linear,angular=m.body._momenta(model.body,s.body); c=m.cable.evaluate(model.cable,s.cable)
    return np.asarray(linear)+c['momentum'],np.asarray(angular)+c['angular_momentum']


class CoupledBodyTests(unittest.TestCase):
    def test_connector_equal_opposite_power_and_momentum(self):
        model,s=fixture(); initial=m.evaluate(model,s)['energy']; p0,l0=momentum(model,s)
        for _ in range(100): s=m.step(model,s,.00001)
        r=m.evaluate(model,s); p,l=momentum(model,s)
        self.assertLess(np.linalg.norm(p-p0),1e-10); self.assertLess(np.linalg.norm(l-l0),1e-9)
        self.assertLess(abs(r['energy']+s.cable.heat+s.connector_heat+s.body_heat-s.constraint_work-initial),1e-8)
        self.assertGreater(np.linalg.norm(np.asarray(s.body)-fixture()[1].body),0.)

    def test_mounted_guide_moves_body_and_preserves_energy(self):
        model,s=fixture(True); initial=m.evaluate(model,s)['energy']; p0,l0=momentum(model,s)
        for _ in range(50): s=m.step(model,s,.000005)
        r=m.evaluate(model,s); p,l=momentum(model,s)
        self.assertLess(np.linalg.norm(p-p0),1e-9); self.assertLess(np.linalg.norm(l-l0),1e-9)
        self.assertLess(abs(r['energy']+s.cable.heat+s.connector_heat+s.body_heat-s.constraint_work-initial),1e-8)
        self.assertGreater(np.linalg.norm(r['body_forces']['u']),0.)

    def test_disabled_connection_recovers_body_kernel(self):
        model,s=fixture(); model=replace(model,connectors=())
        got=m.evaluate(model,s)['body']
        expected=m.body.body_derivative(model.body,s.body,gravity_enabled=False,air_drag_enabled=False)
        self.assertEqual(got,expected)

    def test_gravity_and_duplicate_mass_constraint_guards(self):
        model,s=fixture()
        with self.assertRaises(m.EnergyError): replace(model,gravity_enabled=True)
        with self.assertRaises(m.EnergyError): replace(model,connectors=model.connectors*2)
        with self.assertRaises(m.EnergyError): replace(model,cable=replace(model.cable,pinned=(True,False)))

    def test_full_state_restart_exact_and_source_bound(self):
        model,s=fixture(True)
        for _ in range(3): s=m.step(model,s,.000005)
        doc=json.loads(json.dumps(m.snapshot(model,s))); recovered=m.restore(model,doc)
        self.assertEqual(s,recovered)
        self.assertEqual(m.step(model,s,.000005),m.step(model,recovered,.000005))
        changed=replace(model,connectors=(m.Connector(),))
        with self.assertRaises(m.EnergyError): m.restore(changed,doc)
        doc['state']['body_heat']=1.
        with self.assertRaises(m.EnergyError): m.restore(model,doc)


if __name__=='__main__': unittest.main()
