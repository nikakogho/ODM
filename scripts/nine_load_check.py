"""Check revised static states with the full body derivative and both dense sole meshes."""
from dataclasses import replace
from functools import lru_cache
from unittest.mock import patch

import numpy as np

from scripts import posture_path as p


def original():
    return p.prior.hold.reference()[:3]


@lru_cache(maxsize=1)
def _soles():
    return {name: np.asarray(row['dense']) / 1000
            for name, row in p.pitch.floor.shapes().items()}


def make_checker(original, cfg, m, tips, shape):
    """Rebuild the underlying kernel while holding lower mass and geometry fixed."""
    person, gear = cfg['person'], cfg['equipment']
    p.require(person['mass_kg'] == m.kg and gear['mass_kg'] == 30, 'Changed control masses')
    lower_gear = gear['mass_kg'] * gear['lower_fraction']
    lower = person['mass_kg'] * person['lower_fraction'] + lower_gear
    total = m.weight / m.gravity
    carried = total - m.kg
    p.require(carried > lower_gear and abs(total - lower - m.upperMass) < 1e-9,
              'Added mass must stay on the upper segment')
    adjusted = dict(cfg, equipment=dict(gear, mass_kg=carried, lower_fraction=lower_gear/carried),
                    body=dict(cfg['body'], joint_to_upper_com_local_m=[0., *m.upper]))
    dyn, state, eyes, _ = p.h.run.inputs.adapt(*original, adjusted)
    scene = replace(dyn.i22b, wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m * p.base.PLAN['ratio'])
    body = scene.i21.a5b.body
    np.testing.assert_allclose(
        [body.total_mass_kg, body.lower_mass_kg, body.upper_mass_kg, body.gravity_m_per_s2,
         body.joint_stiffness_local_n_m_per_rad[0], body.joint_limit_local_rad[0],
         scene.wall_stiffness_n_per_m/2, scene.wall_plane_z_m],
        [total, lower, m.upperMass, m.gravity, m.spring, m.limit, m.stiffness, m.wall],
        rtol=0, atol=1e-9)
    np.testing.assert_allclose(body.lower_com_to_joint_local_m, (0., *m.lower), rtol=0, atol=1e-12)
    np.testing.assert_allclose(np.asarray(eyes)[:, 1:], [m.eye, m.eye], rtol=0, atol=1e-12)
    np.testing.assert_allclose(np.asarray(tips)[:, 1:], m.tips, rtol=0, atol=1e-12)
    feet = _soles()[shape]
    registration = p.pitch.floor.frame.registration(m.kg)[0]

    def check(q, f):
        p.require(0 <= f <= 1 and abs(q['ground'] - (1-f)*m.weight) < 1e-7,
                  'Incorrect vertical load split')
        # The kernel obtains its wall points separately from the body configuration.
        with patch.object(p, 'read_tips', lambda: tips):
            return p.validate(scene, state, eyes, feet, registration, q, f)

    return check
