"""Separate the startup algorithm from equilibrium at its tensioned first pose."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_pack as pack

load, b, require = pack.load, pack.b, pack.require
drive, p = load.study.r.drive, load.p
OUTPUT = 'project/nine-preload.json'


def sources():
    pin = pack.sources()
    require(pin == b.read(pack.OUTPUT)['sources'], 'Changed pack comparison')
    return {**pin, **{k: sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (pack.OUTPUT, 'scripts/nine_preload.py')}}


def validate(original, cfg, m, tips, q, share):
    equipment = cfg['equipment']
    lower = equipment['lower_fraction']*equipment['mass_kg']
    changed = dict(cfg, equipment=dict(equipment, mass_kg=m.gearKg, lower_fraction=lower/m.gearKg),
                   body=dict(cfg['body'], joint_to_upper_com_local_m=[0., *m.upper]))
    dyn, state, eyes, _ = p.h.run.inputs.adapt(*original, changed)
    scene = replace(dyn.i22b, wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*p.base.PLAN['ratio'])
    feet = np.array(p.pitch.floor.shapes()['short']['dense'])/1000
    registration = p.pitch.floor.frame.registration(m.kg)[0]
    with patch.object(p, 'read_tips', lambda: tips):
        return p.validate(scene, state, eyes, feet, registration, q, share, q['horizontal'])[:2]


def report():
    pin = sources()
    cfg, base, tips, _ = load.study.transfer(60, 'short')
    tail = cfg['drive']['tail_tension_n']
    ref, length = drive.standing(base, cfg, tail)
    # Hold the control heel position and line force fixed. The flat geometry and
    # line direction are identical. The required floor reaction need not be.
    location = drive.slip.location(base, ref)
    support = base.weight-ref['ground']
    anchor = p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    original = load.reference()
    rows = []
    for src in (load.OUTPUT, pack.OUTPUT):
        for r in b.read(src)['rows']:
            if (r['kg'], r['shape']) != (60, 'short'):
                continue
            pair = r['pairKg']
            m = load.with_mass(base, load.brake_position('short'), pair-7)
            if src == pack.OUTPUT:
                m = pack.with_pack(m, pack.pack_position('short'), pack.pack_mass())
            heel = load.d.n.start(m)
            require(abs(r['heelMm']-heel)<1e-9 and r['gearKg']==m.gearKg, 'Bad mass transfer')
            try:
                start, paid = drive.standing(m, cfg, tail)
            except ValueError as exc:
                if 'different signs' not in str(exc) or heel >= 0:
                    raise
                # Check that the failure already occurs before tension is applied.
                try:
                    m.balance(0.)
                except ValueError as initial:
                    if 'different signs' not in str(initial):
                        raise
                else:
                    raise AssertionError('Later failure')
                entry = 'no flat start'
            else:
                require(start['mode']=='flat' and heel>0 and abs(paid-length)<1e-9, 'Changed entry')
                entry = 'flat'
            share = support/m.weight
            q = drive.slip.advance(m, share, .3, location)
            paid, pull, _ = drive.prior.equal.line.measure(m, q, share, cfg['cable'], dx)
            require(abs(pull-tail)<1e-7 and abs(paid-length)<1e-9 and q['mode']=='flat'
                    and q['direction']==0, 'Changed direct stance')
            if entry=='flat':
                require(all(abs(q[k]-start[k])<1e-8 for k in ('ground','contact','horizontal','z')),
                        'Direct stance differs from regular entry')
            linear, angular = validate(original, cfg, m, tips, q, share)
            rows.append(dict(kg=m.kg, shape='short', gearKg=m.gearKg, pairKg=pair,
                packKg=r.get('packKg',pack.ALLOWANCE), heelMm=heel, entry=entry,
                loadedHeelMm=1000*(q['z']+q['contact']-location), pullN=pull, groundN=q['ground'],
                horizontalN=q['horizontal'], wallN=sum(q['rows']), linear=linear, angular=angular))
    require(len(rows)==6 and pin==sources(), 'Incomplete comparison')
    return dict(sources=pin, rows=rows, transition=None, loadedMotion=None, physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
