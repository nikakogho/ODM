"""Hashed provisional stiff horizontal receiver/floor initialization."""
from dataclasses import replace
import numpy as np
from simulation.src.odm_sim import r13_switched_material as m,r13_support_boundary as boundary
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.tests.test_r13_storage_chain import fixture as cable_fixture


def fixture(cells):
    model,state=compiled_fixture(); chain=m.base.mechanical.chain
    material,local=cable_fixture((0.,-model.body.gravity_m_per_s2,0.),stretch=1+100./2.5e6)
    material=replace(material,cable=replace(material.cable,ea=2.5e6,density=.015,
        carrier_mass=model.body.upper_mass_kg,carrier_inertia=model.body.upper_inertia_local_kg_m2),
        storage=replace(material.storage,density=.015),numerical_backend='compiled')
    if cells>1: material,local=chain.refine_spans(material,local,cells)
    world=m.base.mechanical.world.from_chart(local)
    target=np.array(world.q[6:9]); target[0]-=100./1e5
    receiver=boundary.ReceiverSpring(tuple(map(float,target)),1e5,10.,5000.)
    weight=(model.body.lower_mass_kg+model.body.upper_mass_kg)*model.body.gravity_m_per_s2
    floor=boundary.Pad((0.,-.5,0.),(0.,1.,0.),state.lower.position[1]-.5+weight/1e5,1e5,1000.,5000.)
    shift=len(world.v)-len(state.material.v); old_rotor_start=len(state.material.v)+6
    links=tuple(replace(link,first=link.first+shift if link.first>=old_rotor_start else link.first,
                        second=link.second+shift if link.second>=old_rotor_start else link.second) for link in model.dry_links)
    model=replace(model,material=material,dry_links=links,receiver=receiver,pads=(floor,),compensate_battery_updates=True)
    state=replace(state,material=world,rotor_angles=(0.,0.,0.),rotor_speeds=(0.,0.,0.),
                  electrical=replace(state.electrical,current=0.))
    return model,state
