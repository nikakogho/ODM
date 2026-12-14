"""Necessary sagittal depth of the upper 24 kg with the lower 16 kg centred.

Only regenerate the three initial equilibria. No trajectory integration.
"""
from functools import lru_cache
from hashlib import sha256
from unittest.mock import patch

from scripts import approach_results as approach, flank_pitch as pitch

pb, model = pitch.pb, pitch.m
controls = pb.controls
ROOT = model.ROOT
MASSES = (60, 80, 120)
PROFILES = ('short', 'hip-broad', 'chest-broad')
BOX = dict(kg=24, y=[-150, 420], z=[-420, 350])
# Original pair midpoint as in flank_pitch. The earlier 16 mm window excludes
# two of these starts, whose measured offsets reach 19.756 mm. Round outward.
RADIUS_M = .020


def hashes():
    inputs = (*approach.FILES, approach.run.OUTPUT, 'scripts/posture_balance.py',
              'scripts/posture_bounds.py', 'scripts/divided_balance.py', 'scripts/divided_report.py',
              'scripts/lateral_pitch.py', 'scripts/flank_pitch.py', 'scripts/cargo_pitch.py')
    prior = model.read(approach.run.OUTPUT)['hashes']
    current = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in (*inputs, *prior)}
    if any(current[k] != v for k, v in prior.items()):
        raise ValueError('Changed approach inputs')
    return {**controls.hashes(), **current}


def configuration(kg):
    cfg = model.screen.config_for(model.read(model.REFERENCE), 'original', float(kg), 40)
    with approach.run.study.split.allocation(.4):
        return approach.run.study.primary.configuration(cfg, 40)


def matched_controls():
    cases = approach.assemble(*(model.read(path)['rows'] for path in approach.FILES[:3]))
    rows = []
    for kg in MASSES:
        cfg = configuration(kg)
        quiet = cases[kg, 0, .0005]
        if (cfg['person']['lower_fraction'] != .55 or
                cfg['equipment'] != dict(mass_kg=40, lower_fraction=.4) or
                not all(approach.compare(kg, sign, [cases[kg, sign, t] for t in approach.STEPS])['passed']
                        for sign in approach.SIGNS) or model.b.digest(cfg) != quiet['input_hash']):
            raise ValueError('Unmatched 40 kg approach control')
        rows.append(dict(kg=kg, origin='control', initialization=quiet['initialization_hash'],
                         settingHash=quiet['setting']))
    return rows


@lru_cache(maxsize=1)
def _references(source_key):
    # The existing control reader verifies the original pair and its provenance.
    # Adapt only the expected rows to the new archive, never the old mass settings.
    read = model.read
    archive = dict(read(controls.PRIOR), rows=matched_controls())

    def adapted(path):
        return archive if path == controls.PRIOR else read(path)

    refs = []
    with patch.object(controls.start, 'BASE', controls.start.reference(), create=True), \
            patch.object(model, 'read', adapted), patch.object(model, 'configuration', configuration):
        for kg in MASSES:
            row = controls.control(kg)
            if (not row['reproduced'] or abs(row['upperKg'] - (.45 * kg + 24)) > 1e-9 or
                    abs(row['lowerKg'] - (.55 * kg + 16)) > 1e-9):
                raise ValueError('Incorrect static mass split')
            check = pb.control(row)
            # Match the three independent equilibrium tolerances in posture_bounds.
            if check['positionErrorM'] > 5e-6 or check['shareError'] > .0002 or check['pitchErrorRad'] > .0002:
                raise ValueError('Static control diverged from prepared start')
            refs.append(row)
    if source_key != tuple(sorted(hashes().items())):
        raise ValueError('Inputs changed during initialization')
    return tuple(refs)


def references():
    return _references(tuple(sorted(hashes().items())))


def limits():
    profiles = {p['id']: p for p in model.profiles()}
    refs = references()
    output = []
    with patch.object(model, 'configuration', configuration), \
            patch.dict(pitch.bounds.PLAN, midpointRadiusM=RADIUS_M):
        for ref in refs:
            for name in PROFILES:
                for origin in ('waist', 'hip'):
                    value = pitch.necessary(ref, profiles[name], origin, BOX)
                    output.append(dict(kg=ref['kg'], profile=name, origin=origin,
                                       minDepthMm=value['minDepthMm']))
    return output
