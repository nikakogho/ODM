"""Pelvis-fixed packaging only. Y is up and +Z faces forward. Units are mm."""
import json
from pathlib import Path
import subprocess
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DESIGN = json.loads((HERE/'design.json').read_bytes())


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def poses(profile):
    return json.loads(subprocess.check_output(
        ['node', 'cad/reference.js', profile, 'poses'], cwd=ROOT))


def arrange(scene, setback=0):
    # All equipment axes are permutations of the original nine boxes.
    stock = read('box-audit')['boxes']
    data = DESIGN['layout']
    plane = scene['plane']
    if not 0 <= setback <= 80:
        raise ValueError('Outside the corridor comparison')
    waist = next(m for m in scene['panels'] if m['name']=='Waist')['xyz'][1::3]
    belt = round((min(waist)+max(waist))/2, 2)
    parts = []

    def add(key, side, size, x, y, z):
        parts.append(dict(name=key+{0:'',1:'_R',-1:'_L'}[side], layer=key,
                          sizeMm=list(size), centreMm=[round(side*x,4),round(y+belt,4),round(z-plane,4)]))

    def item(key, side, order, x, y):
        size = [stock[key]['mm'][i] for i in order]
        add(key, side, size, x, y, -size[2]/2)

    add('carrier',0,[504,288,10],0,-51,5)
    item('power',0,[2,1,0],0,22)
    for side in (-1,1):
        item('limiter',side,[1,2,0],135.2,22)
        item('drive',side,[2,0,1],222.2,22)
        item('brake',side,[0,1,2],183,-117)
        item('controller' if side<0 else 'other',side,[1,2,0],52,-117)
        add('storage',side,data['podMm'],295,-54,data['podForwardMm']-setback)
        add('wing',side,[6,72,80],255,0,-30)
        # A candidate corridor above each drive, ending forward of its centre.
        add('corridor',side,[74,16,18],253,90,-60)
        add('turn',side,[18,16,110-setback],281,90,4-setback/2)
        add('exit',side,[34,26,34],281,90,76-setback)
    return parts


def intersects(tris, centre, half):
    """Triangle vs closed box. Test box axes, face normal and nine edge cross axes."""
    mask = np.all((tris.max(axis=1)>=centre-half)&(tris.min(axis=1)<=centre+half),axis=1)
    t = tris[mask]-centre
    if not len(t):
        return False
    edges = np.roll(t,-1,axis=1)-t
    normal = np.cross(edges[:,0],edges[:,1])
    cross = np.cross(edges[:,:,None,:],np.eye(3)).reshape(len(t),9,3)
    axes = np.concatenate((normal[:,None,:],cross),axis=1)
    radius = np.abs(axes)@half
    proj = t@axes.transpose(0,2,1)
    separated = (proj.min(axis=1)>radius+1e-8)|(proj.max(axis=1)<-radius-1e-8)
    return bool(np.any(~np.any(separated,axis=1)))


def screen(scenes, parts, margin=0):
    boxes = [(p['name'],np.array(p['centreMm']),np.array(p['sizeMm'])/2+margin) for p in parts]
    rows = {}
    for scene in scenes:
        hits = []
        for mesh in scene['body']+scene['panels']:
            pts = np.reshape(mesh['xyz'],(-1,3))
            lo,hi = pts.min(axis=0),pts.max(axis=0)
            tris = pts[np.reshape(mesh['indices'],(-1,3))]
            for name,c,h in boxes:
                if (hi<c-h).any() or (lo>c+h).any():
                    continue
                if intersects(tris,c,h):
                    hits.append([name,mesh['name']])
        rows[scene['pose']] = hits
    return rows
