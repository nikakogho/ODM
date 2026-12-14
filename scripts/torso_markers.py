"""Test two torso references on the original clips with a cross-clip fixed-offset control."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import panel_motion as study

sampler = study.replay.sampler
rig = sampler.rig
JS = Path(__file__).with_suffix('.js')
ROOT = study.ROOT


def hashes():
    prior = json.loads((ROOT/'project/panel-spacing.json').read_bytes())
    result = study.hashes(JS)
    for name, expected in {**prior['sources'], 'desk/panel-spacing.js': prior['spacingSha256']}.items():
        if sha256((ROOT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('Changed geometry or motion pipeline')
        result[name] = expected
    for p in (Path(__file__), Path(study.__file__), ROOT/'project/panel-spacing.json'):
        result[p.relative_to(ROOT).as_posix()] = sha256(p.read_bytes()).hexdigest()
    return result


def basis(midpoint, across):
    up = rig.unit(midpoint)
    right = rig.unit(across-up*rig.dot(across, up)[:, None])
    return np.stack((right, up, np.cross(right, up)), axis=2)


def rotation(relative):
    # Nearest proper rotation to the average relative frame.
    u, singular, vt = np.linalg.svd(relative.mean(axis=0))
    if singular.min() < 1e-6:
        raise ValueError('Ambiguous offset')
    return u @ np.diag([1., 1., np.sign(np.linalg.det(u @ vt))]) @ vt


def angular(a, b):
    trace = np.einsum('nij,nij->n', a, b)
    total = np.rad2deg(np.arccos(np.clip((trace-1)/2, -1, 1)))
    up = np.rad2deg(np.arccos(np.clip(rig.dot(a[:, :, 1], b[:, :, 1]), -1, 1)))
    return dict(frameDegrees=sampler.stats(total), upDegrees=sampler.stats(up))


def samples():
    schedule, baseline = sampler.sample()
    if len(baseline) != 662 or len(schedule) != 2:
        raise ValueError('Unexpected recording schedule')
    source, diagnostics = {}, {}
    for name, counts in schedule.items():
        raw = rig.source.load(name, rig.LABELS)
        mask, selected = sampler.scheduled(raw)
        points, _ = rig.project(raw)
        if selected != counts:
            raise ValueError('Changed marker availability')
        vectors = rig.features(points)[0][mask]
        across = (points['RSHO']-points['LSHO'])[mask]
        shoulders = basis(((points['RSHO']+points['LSHO'])/2)[mask], across)
        chest = basis(((points['CLAV']+points['C7'])/2)[mask], across)
        if not np.allclose(shoulders[:, :, [1, 0]].transpose(0, 2, 1), vectors[:, :2], atol=1e-12, rtol=0):
            raise ValueError('Original axes changed')
        missing = {k: int((~np.isfinite(raw[k][::sampler.STRIDE]).all(axis=1)).sum())
                   for k in ['RSHO', 'LSHO', 'CLAV', 'C7']}
        source[name] = shoulders, chest, vectors
        diagnostics[name] = dict(missing=missing, chest=angular(shoulders, chest))
    output = []
    for name, (a, b, vectors) in source.items():
        other, = set(source)-{name}
        train_a, train_b, _ = source[other]
        offset = rotation(train_a.transpose(0, 2, 1) @ train_b)
        adjusted = b @ offset.T
        diagnostics[name].update(offsetFrom=other, adjusted=angular(a, adjusted),
                                 offsetDegrees=angular(np.eye(3)[None], offset[None])['frameDegrees']['max'])
        for i, vector in enumerate(vectors):
            clip, group, pose = baseline[len(output)]
            if clip != name or pose != sampler.pose(vector):
                raise ValueError('Sample pairing changed')
            cases = {'shoulders': pose}
            for key, frame in [('chest', b[i]), ('adjusted', adjusted[i])]:
                changed = vector.copy()
                changed[:2] = frame[:, [1, 0]].T
                cases[key] = sampler.pose(changed)
                if any(cases[key][k] != pose[k] for k in ('left', 'right')):
                    raise ValueError('Changed limb directions')
            output.append([clip, group, cases])
    if len(output) != len(baseline):
        raise ValueError('Incomplete sample series')
    return schedule, diagnostics, output


def report():
    before = hashes()
    schedule, diagnostics, frames = samples()
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda i: study.worker(JS, index=i, frames=frames), range(13)))
    result = study.worker(JS, parts=parts)
    if before != hashes():
        raise ValueError('Inputs changed during replay')
    return dict(scope=__doc__, sources=before, schedule=schedule, angles=diagnostics, **result)


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if dest.exists():
        raise FileExistsError('Use a fresh output')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with dest.open('x', encoding='utf-8', newline='\n') as out:
        print(text, file=out)
