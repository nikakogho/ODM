"""Independently check the common interior using the separating axis theorem."""
from itertools import groupby
from hashlib import sha256
from pathlib import Path
import numpy as np
from scripts import pair_replay as replay

ROOT = replay.ROOT


def hashes():
    return {**replay.hashes(),'scripts/pair_proof.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def encode(points):
    if points!=sorted(points) or len(points)!=len(set(map(tuple,points))):
        raise ValueError('Cell order changed')
    rows = []
    for (x,y),group in groupby(points,key=lambda p:tuple(p[:2])):
        zs = [p[2] for p in group]
        for _,run in groupby(enumerate(zs),key=lambda item:item[1]-item[0]):
            values = [v for _,v in run]
            rows.append([x,y,values[0],values[-1]])
    return rows


def decode(runs):
    return [[x,y,z] for x,y,a,b in runs for z in range(a,b+1)]


def intersects(vertices,centres,half):
    # Separating axes are the three box normals, the triangle normal,
    # and cross products of a triangle edge with a box edge.
    v = np.asarray(vertices).reshape(3,3)
    edges = np.roll(v,-1,axis=0)-v
    normal = np.cross(edges[0],edges[1])
    if np.linalg.norm(normal)<1e-8:
        raise ValueError('Degenerate witness')
    axes = np.vstack([np.eye(3),normal,*[np.cross(edges,k) for k in np.eye(3)]])
    axes = axes[np.any(axes!=0,axis=1)]
    axes /= np.linalg.norm(axes,axis=1)[:,None]
    triangle = v@axes.T
    box = centres@axes.T
    span = (half-1e-6)@np.abs(axes.T)
    return ((box+span>triangle.min(axis=0))&(box-span<triangle.max(axis=0))).all(axis=1)


def survivors(row):
    rest = []
    total = 0
    for option in row['orientations']:
        mm = np.asarray(option['mm'])
        points = decode(option['runs'])
        if not points:
            continue
        low = np.asarray(points,dtype=float)
        high = np.minimum(low+1,[310,420,350]-mm)
        if not row['pair']:
            high[:,0] = 0
        if np.any(high<low):
            raise ValueError('Bad corner')
        total += len(points)
        centres = (low+high+mm)/2
        half = (mm-(high-low))/2
        if not row['pair']:
            centres[:,0] = 0
        blocked = np.zeros(len(low),dtype=bool)
        for tri in row['triangles']:
            blocked |= intersects(tri['vertices'],centres,half)
            if row['pair']:
                blocked |= intersects(tri['vertices'],centres*[-1,1,1],half)
        rest.extend(dict(mm=option['mm'],low=points[i],high=high[i].tolist(),pair=row['pair'])
                    for i in np.flatnonzero(~blocked))
    if total!=row['total']:
        raise ValueError('Dropped cells')
    return rest
