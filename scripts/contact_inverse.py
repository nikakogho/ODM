"""Is the logged wall wrench inside the span of two rotating normal reactions?"""
from hashlib import sha256
import json
import math
from pathlib import Path

from simulation.src.odm_sim import stage08a_multibody_3d as rigid

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / 'work/contact-rows-v1'
CONFIG = ROOT / 'simulation/configs/contact-fixture-v1.json'
REPLAY = ROOT / 'project/motion-replay.json'


def split(points, cop, normal):
    low, high = points
    if not high[1] > low[1] or not normal > 0:
        raise ValueError('Unordered points or unloaded frame')
    share = (cop[1] - low[1]) / (high[1] - low[1])
    forces = (normal * (1-share), normal * share)
    # The sagittal test has only two unknowns. Measure the unmatched third
    # constraint independently, even for nominally symmetric trajectories.
    dx = abs(sum(p[0]*f for p, f in zip(points, forces))/normal - cop[0])
    errors = [abs(sum(forces)-normal),
              abs(sum(p[1]*f for p, f in zip(points, forces)) - cop[1]*normal)]
    if not all(math.isfinite(x) and x < 1e-7 for x in errors):
        raise ValueError('Unmatched normal or moment')
    return share, max(errors), dx, dx*normal


def inspect(run, config, wall_z, threshold):
    frames = run['frames']
    start = frames[0]
    eye_y = (start['left_eye'][1] + start['right_eye'][1])/2
    inv = rigid.quat_conjugate(rigid.quat_normalize(start['lower_q']))
    markers = []
    for offset in config['roller_rows_y_m']:
        at = (0., eye_y + offset - config['eye_y_m'], wall_z)
        markers.append(rigid.rotate(inv, rigid.sub(at, start['lower'])))
    shares, errors, lateral, yaw = [], [], [], []
    for f in frames:
        q = rigid.quat_normalize(f['lower_q'])
        points = [rigid.add(f['lower'], rigid.rotate(q, v)) for v in markers]
        share, err, dx, dyaw = split(points, f['cop'], f['wall_n'])
        lateral.append(dx)
        yaw.append(dyaw)
        shares.append(share)
        errors.append(err)
    minima = [min(s, 1-s) for s in shares]
    i = minima.index(min(minima))
    return dict(kg=run['person_kg'], n=len(shares), high_initial=shares[0],
                high_min=min(shares), high_max=max(shares), minimum_share=minima[i],
                limiting_row='upper' if shares[i] < .5 else 'lower', limiting_s=frames[i]['t'],
                nonpositive_frames=sum(x <= 0 for x in minima),
                below_margin_frames=sum(x < threshold for x in minima),
                max_force_pitch_error_si=max(errors), max_lateral_m=max(lateral),
                max_yaw_error_Nm=max(yaw))


def report():
    inputs = (STUDY/'protocol.json', CONFIG, REPLAY)
    protocol, cfg, replay = [json.loads(p.read_bytes()) for p in inputs]
    threshold = protocol['limits']['minimum_row_share']
    runs = replay['runs']
    if (threshold != cfg['minimum_row_share'] or [r['person_kg'] for r in runs] != list(range(60,121,10))
            or sum(len(r['frames']) for r in runs) != 3697):
        raise ValueError('Changed input set')
    results = [inspect(r, cfg, replay['wall_z_m'], threshold) for r in runs]
    return dict(scope=__doc__, hashes={p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                                      for p in (*inputs, Path(__file__))},
                compression_pass=all(x['nonpositive_frames'] == 0 for x in results),
                all_above_margin=all(x['below_margin_frames'] == 0 for x in results), cases=results)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
