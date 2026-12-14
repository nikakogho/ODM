"""Compare left and right travel in the archived nominal runs, without changing dynamics."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import span_replay as replay

OUTPUT = 'project/shared-travel.json'


def project(samples):
    def diff(x, key):
        return x['left_' + key] - x['right_' + key]

    initial = diff(samples[0], 'paid_length_m')
    differences = [initial - diff(s, 'paid_length_m') for s in samples]
    peak = max(range(len(samples)), key=lambda i: abs(differences[i]))
    # At each time the mean minimises the larger absolute travel error.
    error = abs(differences[peak]) / 2
    return dict(samples=len(samples), worstAtS=samples[peak]['elapsed_i2_2c_s'],
                maxTravelGapMm=round(2000*error, 10), maxPerSideErrorMm=round(1000*error, 10),
                maxSpeedGapMmS=round(1000*max(abs(diff(x, 'retrieval_speed_m_per_s')) for x in samples), 10),
                maxTensionGapN=round(max(abs(diff(x, 'tension_n')) for x in samples), 10))


def report():
    paths = (replay.SUMMARY, 'scripts/shared_travel.py', 'scripts/span_replay.py', 'scripts/motion_replay.py')
    hashes = {p: sha256((replay.ROOT/p).read_bytes()).hexdigest() for p in paths}
    index = replay.motion.verified(replay.SUMMARY, replay.SUMMARY_SHA)
    expected = {(k, .0005) for k in range(60, 121, 10)} | {(k, .00025) for k in [60, 120]}
    rows = []
    for r in index['rows']:
        expected.remove((r['kg'], r['dt_s']))
        raw = json.loads((replay.TRACES/r['trace_file']).read_bytes())
        replay.verify_trace(raw, r)
        equipment = raw['inputs']['equipment']
        if round(equipment['mass_kg'], 3) != 66.743 or not all(r['checks'].values()):
            raise ValueError('Different control')
        samples = replay.paired_samples(raw['samples'])[1:]
        rows.append(dict(kg=r['kg'], dtS=r['dt_s'], trace=r['trajectory_hash'], **project(samples)))
    if expected:
        raise ValueError('Missing nominal run')
    return dict(sources=hashes, gearKg=66.743, rows=rows, sharedDriveTested=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
