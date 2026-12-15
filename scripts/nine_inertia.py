"""Carry signed upper point-mass changes into the short model's diagonal inertia."""
from copy import deepcopy
from math import sqrt

from scripts import nine_pack as pack

require = pack.require


def adjust(cfg, base, m):
    """Retain the original aggregate inertia and change only the two box groups.

    The motion solver uses the x component for sagittal pitch. Box centres
    represent point masses, with no model of their internal distribution.
    """
    changed = deepcopy(cfg)
    person, gear, body = (changed[k] for k in ('person', 'equipment', 'body'))
    lower_gear = gear['mass_kg'] * gear['lower_fraction']
    lower = lower_gear + person['mass_kg'] * person['lower_fraction']
    require(person['mass_kg'] == base.kg == m.kg == 60 and gear['mass_kg'] == 30
            and abs(lower + base.upperMass - base.kg - 30) < 1e-9
            and abs(lower + m.upperMass - m.kg - m.gearKg) < 1e-9
            and abs(m.weight/m.gravity - lower - m.upperMass) < 1e-9, 'Changed mass allocation')
    before, after = (0., *base.upper), (0., *m.upper)
    require(tuple(body['joint_to_upper_com_local_m']) == before and base.lower == m.lower
            and tuple(body['lower_com_to_joint_local_m']) == (0., *base.lower),
            'Changed reference geometry')
    if m.gearKg == 30:
        require(before == after and m.upperMass == base.upperMass, 'Changed control')
        return changed

    brake = pack.load.brake_position('short')
    power = pack.pack_position('short')
    boxes = pack.b.read('project/nine-boxes.json')['layouts']['flat']['items']
    left, right = [item['centre'][0]/1000 for item in boxes if item['key'] == 'brake']
    pair_delta = 8.56 - 7.
    pack_delta = pack.pack_mass() - pack.ALLOWANCE
    points = [(base.upperMass, before), (pair_delta/2, (left, *brake)),
              (pair_delta/2, (right, *brake)), (pack_delta, (0., *power))]
    require(abs(sum(mass for mass, _ in points) - m.upperMass) < 1e-9 and
            all(abs(sum(mass * pos[i] for mass, pos in points) - m.upperMass * after[i]) < 1e-10
                for i in range(3)), 'Not the short 8.56 kg pair and nominal pack comparison')

    # Translate the original segment to the new centre and evaluate all
    # signed mass increments about that same centre. Only diagonal terms
    # are represented by the existing kernel.
    radii = []
    for axis, radius in enumerate(body['upper_radius_gyration_m']):
        inertia = base.upperMass * radius**2
        inertia += sum(mass * sum((pos[i] - after[i])**2 for i in range(3) if i != axis)
                       for mass, pos in points)
        require(inertia > 0, 'Non-positive upper inertia')
        radii.append(sqrt(inertia / m.upperMass))
    gear.update(mass_kg=m.gearKg, lower_fraction=lower_gear/m.gearKg)
    body.update(joint_to_upper_com_local_m=list(after), upper_radius_gyration_m=radii)
    return changed
