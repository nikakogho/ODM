"""Cross the 13 aggregate drawings with the original two-clip wrap replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import rig_replay as replay

ROOT = replay.ROOT
JS = Path(__file__).with_suffix('.js')
PRIOR = ROOT / 'project/rig-replay.json'
WORKERS = 3


def sources():
    paths = (JS, Path(__file__), PRIOR)
    return {**replay.sources(), **{p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                                   for p in paths}}


def batch(samples):
    request = dict(frames=[s[2] for s in samples], options=replay.OPTIONS)
    proc = subprocess.run(['node', str(JS)], text=True, capture_output=True, timeout=175,
                          input=json.dumps(request, allow_nan=False))
    if proc.returncode:
        raise RuntimeError(proc.stderr[:600])
    data = json.loads(proc.stdout)
    if any(len(scores) != len(samples) for scores in data.values()):
        raise ValueError('Missing scores')
    return data


def aggregate(rows):
    scores = [row[-1] for row in rows]
    peaks = {}
    for key in replay.METRICS:
        name, clip, group, s = max(rows, key=lambda x: x[-1][key])
        peaks[key] = dict(profile=name, clip=clip, group=group, panel=s[key+'Panel'])
    return dict(**replay.summary(scores), peaks=peaks, regions=replay.regions(scores),
                bodyOrSelf=sum(bool(s['body'] or s['self']) for s in scores),
                bodyAndSelf=sum(bool(s['body'] and s['self']) for s in scores))


def recurrence(data):
    result = {}
    for flag in ('body', 'self', 'bodyOrSelf'):
        hist = [0] * (len(data) + 1)
        for same_time in zip(*data.values(), strict=True):
            count = sum(bool(s['body'] or s['self']) if flag == 'bodyOrSelf' else bool(s[flag])
                        for s in same_time)
            hist[count] += 1
        result[flag] = hist
    return result


def report():
    hashes = sources()
    prior = json.loads(PRIOR.read_bytes())
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    counts, samples = replay.sample()
    if (len(set(ids)) != 13 or len(ids) != 13 or len(samples) != 662 or counts != prior['counts']
            or prior['options'] != replay.OPTIONS or prior['stride'] != replay.STRIDE or prior['start'] != 0
            or prior['recordings'] != replay.rig.source.PLAN['files']):
        raise ValueError('Changed schedule or profile set')
    size = (len(samples) + WORKERS - 1) // WORKERS
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        pieces = list(pool.map(batch, [samples[i:i+size] for i in range(0, len(samples), size)]))
    if any(list(part) != ids for part in pieces):
        raise ValueError('Missing profiles')
    data = {k: [s for part in pieces for s in part[k]] for k in ids}
    rows = {k: [(k, clip, group, s) for (clip, group, _), s in zip(samples, data[k], strict=True)]
            for k in ids}
    all_rows = [r for series in rows.values() for r in series]
    by_profile = {k: aggregate(v) for k, v in rows.items()}
    expected = prior['variants']['wrap']
    if (replay.summary(data['middle']) != expected['overall']['sampled']
            or by_profile['middle']['regions'] != expected['sampledRegions']):
        raise ValueError('Earlier middle-profile scores did not reproduce')
    for clip in counts:
        scores = [row[-1] for row in rows['middle'] if row[1] == clip]
        if replay.summary(scores) != expected['byRecording'][clip]['sampled']:
            raise ValueError('Earlier recording scores did not reproduce')
    if hashes != sources():
        raise ValueError('Study inputs changed')
    return dict(scope=__doc__, hashes=hashes, layout='wrap', options=replay.OPTIONS,
                stride=replay.STRIDE, start=0, counts=counts, recordings=prior['recordings'],
                overall=aggregate(all_rows), byProfile=by_profile, recurrence=recurrence(data),
                byRecording={k: aggregate([r for r in all_rows if r[1] == k]) for k in counts})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    output = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as out:
        print(output, file=out)
