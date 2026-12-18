"""Generate R2 hip packaging solids and garment surfaces. No human use or fabrication."""
import argparse
from collections import Counter
import json
from pathlib import Path
from itertools import combinations
import struct

import cadquery as cq
import numpy as np

from layout import DESIGN, HERE, arrange, poses, read, screen

COLORS = dict(body='C4CFD8', garment='203D5A', carrier='34485E', wing='34485E',
              brake='C46043', limiter='C46043', drive='137479', controller='5C7290',
              other='5C7290', power='ECAF45', storage='25A69E', exit='FD803E',
              turn='FDA760', corridor='FDA760')


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sheet(points,faces):
    # No thickness is known. Retain open sheet boundaries and original triangles.
    surfaces = []
    for tri in faces:
        wire = cq.Wire.makePolygon([cq.Vector(*p) for p in points[tri]],close=True)
        surfaces.append(cq.Face.makeFromWires(wire))
    sewn = cq.Shell.makeShell(surfaces)
    check(len(sewn.Faces())==len(faces) and sewn.isValid(),'Panel topology')
    return sewn


def glb(meshes, dest):
    """glTF 2.0 binary in metres. Repair neither open boundaries nor contacts."""
    data = bytearray()
    doc = dict(asset=dict(version="2.0",generator="ODM packaging study"),scene=0,
               scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[])
    def store(values, index=False):
        array = np.asarray(values,dtype='<u4' if index else '<f4')
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=array.nbytes))
        data.extend(array.tobytes())
        doc['accessors'].append(dict(bufferView=len(doc['bufferViews'])-1,count=len(array),
            componentType=5125 if index else 5126,type="SCALAR" if index else "VEC3",
            min=np.atleast_1d(array.min(axis=0)).tolist(),max=np.atleast_1d(array.max(axis=0)).tolist()))
        return len(doc['accessors'])-1

    for i,(name,layer,verts,tris) in enumerate(meshes):
        a,b,c = verts[tris].transpose(1,0,2)
        normals = np.zeros_like(verts,dtype=float)
        fn = np.cross(b-a,c-a)
        for side in tris.T:
            np.add.at(normals,side,fn)
        normals[np.linalg.norm(normals,axis=1)<1e-12] = (0,1,0)
        normals /= np.linalg.norm(normals,axis=1,keepdims=True)
        doc['scenes'][0]['nodes'].append(i)
        doc['nodes'].append(dict(mesh=i,name=name,extras=dict(layer=layer)))
        mat = COLORS[layer]
        rgb = [int(mat[k:k+2],16)/255 for k in (0,2,4)]
        doc['materials'].append(dict(name=layer,doubleSided=True,pbrMetallicRoughness=dict(
            baseColorFactor=[v**2.2 for v in rgb]+[1],metallicFactor=.06,roughnessFactor=.68)))
        doc['meshes'].append(dict(name=name,primitives=[dict(material=i,indices=store(tris.ravel(),True),
            attributes=dict(POSITION=store(verts/1000),NORMAL=store(normals)))]))
    doc['buffers'] = [dict(byteLength=len(data))]
    head = json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
    head += b' '*(-len(head)%4)
    dest.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(head)+len(data)+28,len(head),b'JSON')
                     +head+struct.pack('<I4s',len(data),b'BIN\x00')+data)


def ledger(tag):
    prior = json.loads((HERE/'r1/report.json').read_bytes())[tag]['ledger']
    rows = [dict(row) for row in prior['rows'] if row['layer'] not in ('frame','contact')]
    for row in rows:
        row['basis'] = 'R1 comparison'
    rows.append(dict(layer='carrier',label='Carrier, wings and line interfaces',
                     kg=None,usd=None,basis='unpriced'))
    kg = sum(r['kg'] for r in rows if r['kg'] is not None)
    usd = round(sum(r['usd'] for r in rows if r['usd'] is not None),2)
    check(usd==prior['pricedNewUsd'] and prior['paidUsd']==read('budget')['paid'],'Price drift')
    return dict(rows=rows,assignedReferenceKg=round(kg,6),installedKg=None,
                paidUsd=prior['paidUsd'],pricedNewUsd=usd,
                withPaidUsd=round(usd+prior['paidUsd'],2),completeUsd=None)


def rounded(size, radius):
    return cq.Workplane().box(*size).edges().fillet(radius).val()


def shape(part):
    """Round the visual envelopes. The full unrounded boxes govern every pose check."""
    size,layer = part['sizeMm'],part['layer']
    radius = dict(drive=28,brake=30,limiter=18,controller=11,other=11,power=13,
                  carrier=24,storage=DESIGN['layout']['podRadiusMm'])
    if layer in radius and layer!='storage':
        axis = 'X' if layer=='drive' else 'Z'
        work = cq.Workplane().box(*size).edges('|'+axis).fillet(radius[layer])
        solid = work.edges('not |'+axis).fillet(3 if layer=='carrier' else 5).val()
    else:
        solid = rounded(size,dict(wing=2,corridor=5,turn=5,exit=10).get(layer,radius['storage']))
    return solid.translate(tuple(part['centreMm']))


def storage_check():
    layout = DESIGN['layout']
    inset,radius = layout['trialInsetMm'],layout['podRadiusMm']
    gross = rounded(layout['podMm'],radius).Volume()/1e6
    interior = rounded(np.array(layout['podMm'])-2*inset,radius-inset).Volume()/1e6
    return dict(grossPerSideL=round(gross,5),trialInsetMm=inset,
                insetPerSideL=round(interior,5),oldProjectionL=read('nine-trim-space')['perSideL'],
                usableCapacityL=None)


def build(tag,out):
    scenes = poses(tag)
    surface = scenes[0]
    layout = DESIGN['layout']
    parts = arrange(surface,layout['setbackMm'])
    budget = ledger(tag)
    model = cq.Assembly(name='ODM_'+DESIGN['revision']+'_'+tag)
    meshes,hard = [],{}
    def add(name,layer,obj):
        check(obj.isValid(),name+' invalid')
        model.add(obj,name=name,color=cq.Color(*(v/255 for v in bytes.fromhex(COLORS[layer]))))
        pts,faces = obj.tessellate(.25,.25)
        meshes.append((name,layer,np.array([p.toTuple() for p in pts]),np.asarray(faces)))
        if layer!='garment':
            hard[name] = obj

    for group in ('body','panels'):
        for i,m in enumerate(surface[group]):
            v = np.array(m['xyz']).reshape(-1,3)
            f = np.array(m['indices']).reshape(-1,3)
            name = group+'_'+str(i+1)+'_'+m['name'].replace(' ','_')
            if group=='body':
                meshes.append((name,'body',v,f))
            else:
                add(name,'garment',sheet(v,f))
    for part in parts:
        add(part['name'],part['layer'],shape(part))
    bounds = cq.Compound.makeCompound(list(hard.values())).BoundingBox()
    pairs = list(combinations(hard,2))
    hits = []
    for k,j in pairs:
        if hard[k].distance(hard[j])<1e-5:
            volume = hard[k].intersect(hard[j]).Volume()
            hits.append(dict(parts=[k,j],overlapMm3=round(volume,4)))
            check(volume < 1e-4, 'Solid overlap '+k+' / '+j)
    path = out/(tag+'.step')
    model.export(str(path))
    imported = cq.importers.importStep(str(path)).val()
    check(imported.isValid() and len(imported.Solids())==len(hard),'STEP round trip')
    glb(meshes,out/(tag+'.glb'))
    margin = layout['checkMarginMm']
    initial = screen(scenes,arrange(surface))
    final = screen(scenes,parts,margin)
    print(tag,len(hard),'solids',sum(bool(h) for h in final.values()),'flagged poses',flush=True)
    return dict(revision=DESIGN['revision'],statureMm=surface['stature'],planeMm=surface['plane'],
        layers=dict(Counter(m[1] for m in meshes)),stepSolids=len(hard),parts=parts,
        equipmentBoundsMm=[round(x,2) for x in (bounds.xlen,bounds.ylen,bounds.zlen)],
        packagePairsChecked=len(pairs),touchOrOverlap=hits,storage=storage_check(),
        setbackMm=layout['setbackMm'],originalHits=initial,marginMm=margin,poseHits=final,
        ledger=budget)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE)
    out = parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    report = {tag:build(tag,out) for tag in DESIGN['profiles']}
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf8')
