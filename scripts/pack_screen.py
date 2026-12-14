"""Identify poses with block conflicts on example builds, then replay those poses on the survey."""
from hashlib import sha256
from pathlib import Path
import json
from scripts import pack_motion as prior, order_run

ROOT, JS = prior.ROOT, Path(__file__).with_name('pack_pose.js')


def hashes():
    names = ('project/pack-motion.json','scripts/pack_pose.js','scripts/pack_screen.py')
    return {**prior.hashes(),**{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def compute():
    before = hashes()
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    poses = [q['id'] for q in json.loads((ROOT/'project/rig-poses.json').read_bytes())['poses']]
    tasks = [{k:r[k] for k in order_run.source.rig.MM} for r in order_run.source.survey()]

    def group(inputs,keys,n):
        rows = order_run.batch(inputs,n,JS,frames=keys)
        if any(len(r)!=len(keys) for r in rows):
            raise ValueError('Missing results')
        return {k:[r[i] for r in rows] for i,k in enumerate(keys)}

    examples = {str(n):group(ids,poses,n) for n in (28,56)}
    selected = [k for k in poses if any(prior.flags(r[m][s]) for grid in examples.values()
                for r in grid[k] for m in prior.MODES for s in prior.KEYS)]
    if not selected or len(ids)!=13 or len(poses)!=16 or len(tasks)!=5428:
        raise ValueError('Review sample')
    survey = {str(n):group(tasks,selected,n) for n in (28,56)}
    if before!=hashes():
        raise ValueError('Changed inputs')
    return before,examples,survey
