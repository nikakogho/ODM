"""Repeat the virtual panel comparison for three estimates of torso motion."""
from hashlib import sha256
import json
from pathlib import Path
from scripts import torso_markers as torso, clip_run as replay

ROOT, JS = replay.ROOT, Path(__file__).with_name('panel_share.js')


def hashes():
    names = ('scripts/share_run.py','scripts/panel_share.js','scripts/torso_markers.py','project/torso-markers.json')
    return {**replay.hashes(),**torso.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}}


def compute():
    before = hashes()
    schedule,_,frames = torso.samples()
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    results = replay.source.control.batches(ids,'measure',frames,size=1,script=JS)
    if len(ids)!=13 or len(frames)!=662 or any(len(rows)!=662 for rows in results):
        raise ValueError('Incomplete sample')
    if before!=hashes():
        raise ValueError('Changed sources')
    return before,schedule,[(clip,group) for clip,group,_ in frames],results
