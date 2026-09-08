from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_powered_material as m
from simulation.tests.test_r13_articulated_hybrid import fixture as mechanical_fixture


def fixture():
    base,state=mechanical_fixture(); assembly=m.mechanical.physical.assembly
    rotors=(assembly.Rotor(.002),assembly.Rotor(.01),assembly.Rotor(.002))
    n=len(state.material.v)+6
    model=m.Model(base.material,base.body,base.contact,rotors,
                  (assembly.DryLink(n+1,n+2,.2,.15),assembly.DryLink(n+2,14,.1,.08)),
                  gear=replace(m.gear.Model(),motor_inertia=.002))
    state=m.State(state.material,state.lower,(.032,0.,0.),(32.,1.,2.),electrical=m.electrical.State(current=1.))
    return model,state


class PoweredMaterialTests(unittest.TestCase):
    def test_common_instantaneous_energy_in_all_quadrants(self):
        model,start=fixture(); rng=np.random.default_rng(1927)
        for _ in range(30):
            current=float(rng.uniform(-3.,3.)); speed=float(rng.uniform(-50.,50.))
            state=replace(start,rotor_angles=(float(rng.uniform(-.08,.08)),0.,0.),
                          rotor_speeds=(speed,1.,2.),electrical=replace(start.electrical,current=current))
            for mode in ('pwm','snubber'):
                command=m.Command(duty=float(rng.uniform(-.5,.5)) if mode=='pwm' else 0.,mode=mode,dump=True)
                row=m.evaluate(model,state,command)
                residual=row['energy_rate']+row['friction_power_loss']+row['joint_heat_power']+row['gear_heat_power']+row['electrical_heat_power']-row['external_power']-row['constraint_power']-row['static_power']
                self.assertLess(abs(residual),1e-8)
                self.assertAlmostEqual(row['external_power'],0.,places=12)

    def test_shared_evolution_refinement_and_restart(self):
        model,start=fixture(); initial=m.accounted(model,start); command=m.Command(.1)
        coarse=start; fine=start
        for _ in range(4): coarse=m.step(model,coarse,1e-6,command)
        for _ in range(8): fine=m.step(model,fine,.5e-6,command)
        self.assertLess(abs(m.accounted(model,fine)-initial),1e-8)
        np.testing.assert_allclose(m.packed(coarse),m.packed(fine),rtol=0,atol=1e-9)
        self.assertNotEqual(fine.electrical.current,start.electrical.current)
        self.assertNotEqual(fine.rotor_angles,start.rotor_angles)
        self.assertEqual(fine.electrical.time,fine.material.time)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,fine))))
        self.assertEqual(restored,fine)
        self.assertEqual(m.step(model,restored,1e-6,command),m.step(model,fine,1e-6,command))

    def test_fault_boundaries_not_silently_replaced_by_zero_pwm(self):
        model,state=fixture()
        with self.assertRaises(m.EnergyError): m.Command(mode='power_loss')
        with self.assertRaises(m.EnergyError): m.Command(.1,mode='snubber')
        with self.assertRaisesRegex(m.EnergyError,'BMS topology'): m.evaluate(model,replace(state,electrical=replace(state.electrical,bus=30.)))
        with self.assertRaisesRegex(m.EnergyError,'dump topology'): m.evaluate(model,replace(state,electrical=replace(state.electrical,bus=60.)),m.Command(battery_connected=False))
        with self.assertRaises(m.EnergyError): m.step(model,state,.01)
        with self.assertRaises(m.EnergyError): m.validate(model,replace(state,electrical=replace(state.electrical,time=1.)))

    def test_metadata_and_snapshot_integrity(self):
        model,state=fixture()
        with self.assertRaises(m.EnergyError): replace(model,circuit=replace(model.circuit,inertia=.003))
        payload=m.snapshot(model,state); payload['state']['gear_heat']=1.
        with self.assertRaises(m.EnergyError): m.restore(model,payload)


if __name__=='__main__': unittest.main()
