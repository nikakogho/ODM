"""Separate rim height, distance to the band, and triangle crossings in upright drawings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import panel_pilot as pilot

ROOT, read, require = pilot.ROOT, pilot.read, pilot.require
OUTPUT = 'project/panel-chest.json'
JS = 'scripts/panel_chest.js'
KINDS = ('original','uniform','separate')
MESHES = ('standard','resampled')
EPS = 1e-7


def sources():
    require(pilot.sources()==read(pilot.OUTPUT)['sources'],'Changed pilot')
    files = [pilot.OUTPUT, JS, 'scripts/panel_chest.py', 'scripts/rig_audit.js',
             'scripts/relax_panels.js','scripts/shoulder_map.js','scripts/belt_map.js',
             'desk/chest-rim.js','desk/rig-bands.js','desk/belt-curve.js']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def grids(data,row,along):
    # Rebuild both sets of points and check every edge against the frozen pilot targets.
    base,ref,edges = [np.array(data[k]) for k in ('base','ref','edges')]
    targets,_,pick = pilot.prepare(base,ref,edges,along,row)
    standing = np.array(row['standing'])
    single = (min(standing)+max(standing))/2
    original = np.array(row['original'])
    out = dict(original=original)
    for k,pair in zip(KINDS[1:],[(single,single),pilot.study.choose(along,standing)],strict=True):
        scaled = pilot.scale(base,*pair)
        fixed = np.array([pilot.waist.join(pilot.ends.place(p,q),q)
                          for p,q in zip(scaled,original,strict=True)])
        lengths = np.linalg.norm(fixed[:,edges[:,0]]-fixed[:,edges[:,1]],axis=2).ravel()
        np.testing.assert_allclose(lengths/ref,targets[k],atol=1e-10,rtol=0)
        out[k] = fixed
    return {k:v.tolist() for k,v in out.items()},pick


def dot(a,b):
    return np.sum(a*b,axis=-1)


def distances(points,triangles):
    # Orthogonal projection if it lands inside the triangle, otherwise nearest segment.
    p = points[:,None,:]
    a,b,c = triangles.transpose(1,0,2)
    normal = np.cross(b-a,c-a)
    area2 = np.linalg.norm(normal,axis=1)
    require(min(area2)>EPS,'Degenerate chest triangle')
    normal = normal/area2[:,None]
    inside = np.ones((len(points),len(a)),dtype=bool)
    distance = np.full(inside.shape,np.inf)
    for x,y in ((a,b),(b,c),(c,a)):
        edge = y-x
        inside &= dot(np.cross(edge,p-x),normal)>=0
        t = np.clip(dot(p-x,edge)/dot(edge,edge),0,1)
        distance = np.minimum(distance,np.linalg.norm((p-x)-t[:,:,None]*edge,axis=2))
    return np.where(inside,np.abs(dot(p-a,normal)),distance).min(axis=1)


def rim_height(points,rim):
    # Intersect a horizontal direction from the spine with the rim in plan view.
    # Columns go once around the spine in increasing atan2(x,z) order.
    angle = np.unwrap(np.arctan2(rim[:,0],rim[:,2]))
    require(min(np.diff(np.r_[angle,angle[0]+2*np.pi]))>0,'Unordered band')
    theta = (np.arctan2(points[:,0],points[:,2])-angle[0])%(2*np.pi)+angle[0]
    i = np.searchsorted(angle,theta,side='right')-1
    a,b = rim[i],rim[(i+1)%len(rim)]
    perpendicular = np.column_stack([points[:,2],np.zeros(len(points)),-points[:,0]])
    t = dot(a,perpendicular)/dot(a-b,perpendicular)
    require(min(t)>=-EPS and max(t)<=1+EPS,'Unresolved rim angular interval')
    return a[:,1]+t*(b[:,1]-a[:,1])


def ray_scale(points,triangles):
    # Independent horizontal ray/triangle check from the upright spine at each tip height.
    origin = points*np.array([0.,1.,0.])
    direction = (points-origin)[:,None,:]
    a,b,c = triangles.transpose(1,0,2)
    h = np.cross(direction,c-a)
    det = dot(b-a,h)
    good = abs(det)>1e-10
    denom = np.where(good,det,1.)
    s = origin[:,None,:]-a
    q = np.cross(s,b-a)
    u,v,t = dot(s,h)/denom,dot(direction,q)/denom,dot(c-a,q)/denom
    hits = good&(u>=-1e-10)&(v>=-1e-10)&(u+v<=1+1e-10)&(t>0)
    first = np.min(np.where(hits,t,np.inf),axis=1)
    last = np.max(np.where(hits,t,-np.inf),axis=1)
    require(np.all(last-first<=1e-8),'More than one band depth on the same ray')
    return first


def check(grid,mesh,k):
    points = np.array(grid)[:,40:].reshape(20,3)
    surface = np.array(mesh['positions']).reshape(4,-1,3)
    triangles = surface.reshape(-1,3)[np.array(mesh['indices']).reshape(-1,3)]
    low = points[:,1]-rim_height(points,surface[0])
    high = rim_height(points,surface[-1])-points[:,1]
    covered = (low>=-EPS)&(high>=-EPS)
    scale = ray_scale(points,triangles)
    require(np.array_equal(covered,np.isfinite(scale)),'Ambiguous height projection')
    radial = (1-scale)*np.linalg.norm(points[:,[0,2]],axis=1)
    # A crossing-free panel can lie entirely inside or outside the band at its tips.
    directions = []
    for name,ok,offset in zip(mesh['outcomes'][k],covered.reshape(4,5),radial.reshape(4,5),strict=True):
        if name=='none':
            directions.append('uncovered' if not all(ok) else 'outside' if min(offset)>EPS
                              else 'inside' if max(offset)<-EPS else 'mixedOrTouching')
    separation = distances(points,triangles)
    require(np.all(separation[covered]<=abs(radial[covered])+EPS),'Distance exceeds radial path')
    crosses = mesh['outcomes'][k]
    return dict(below=int(sum(low < -EPS)),above=int(sum(high < -EPS)),
                minLower=float(low.min()),minUpper=float(high.min()),peak=float(max(separation)),
                anyCross=any(c!='none' for c in crosses),beyond='beyond' in crosses,
                noCross=directions)


def summary(rows):
    return dict(below=sum(r['below']>0 for r in rows),above=sum(r['above']>0 for r in rows),
                allInHeight=sum(r['above']+r['below']==0 for r in rows),
                belowPoints=sum(r['below'] for r in rows),abovePoints=sum(r['above'] for r in rows),
                minLowerMm=min(r['minLower'] for r in rows),minUpperMm=min(r['minUpper'] for r in rows),
                medianWorstMm=float(np.median([r['peak'] for r in rows])),
                worstMm=max(r['peak'] for r in rows),anyCross=sum(r['anyCross'] for r in rows),
                beyond=sum(r['beyond'] for r in rows),noCrossPanels=sum(len(r['noCross']) for r in rows),
                noCrossSides={k:sum(r['noCross'].count(k) for r in rows)
                              for k in ('uncovered','inside','outside','mixedOrTouching')})


def report():
    pin = sources()
    old = read(pilot.OUTPUT)
    people = pilot.survey.survey()
    require(len(people)==old['eligible'] and old['pilot']['paired']==pilot.SIZE,'Changed sample')
    tasks = [{k:people[i][k] for k in pilot.survey.rig.MM} for i in pilot.indices(len(people))]
    data = pilot.measure(tasks,[])
    along = np.array(pilot.study.js('{"choices":[]}')['along'])
    inputs = []
    picks = []
    for p,row in zip(tasks,data['rows'],strict=True):
        require('failed' not in row,'Missing original panel')
        built,pick = grids(data,row,along)
        inputs.append(dict(p=p,grids=built))
        picks.append(pick)
    require(picks.count('separate')==old['pilot']['pickedSeparate'],'Changed standing choices')
    bands = json.loads(subprocess.check_output(['node',JS],input=json.dumps(inputs,allow_nan=False),
                       text=True,cwd=ROOT,timeout=180))
    output = {}
    for mesh in MESHES:
        output[mesh] = {k:[check(x['grids'][k],b[mesh],k) for x,b in zip(inputs,bands,strict=True)]
                        for k in KINDS}
    changes = {}
    for k in KINDS:
        pairs = list(zip(output['standard'][k],output['resampled'][k],strict=True))
        changes[k] = dict(beyondFlips=sum(a['beyond']!=b['beyond'] for a,b in pairs),
                          maxDistanceChangeMm=max(abs(a['peak']-b['peak']) for a,b in pairs))
    cases = {mesh:{k:summary(rows) for k,rows in methods.items()} for mesh,methods in output.items()}
    paired = {}
    for mesh in MESHES:
        a,b = output[mesh]['uniform'],output[mesh]['separate']
        pairs = list(zip(a,b,strict=True))
        paired[mesh] = dict(closer=sum(v['peak']<u['peak']-EPS for u,v in pairs),
                            farther=sum(v['peak']>u['peak']+EPS for u,v in pairs),
                            addedBeyond=sum(v['beyond'] and not u['beyond'] for u,v in pairs),
                            removedBeyond=sum(u['beyond'] and not v['beyond'] for u,v in pairs))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,drawings=len(inputs),pointsPerDrawing=20,cases=cases,changes=changes,paired=paired,
                motionVerified=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),separators=(',',':'),allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
