"""Generate R1 packaging solids and garment surfaces. No human use or fabrication."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import struct

import cadquery as cq
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT/'cad'
def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())

DESIGN = json.loads((HERE/'design.json').read_bytes())
COLORS = dict(body='C4CFD8', garment='22496B', frame='506679', contact='F49355',
              brake='EF7041', limiter='C3502C', drive='047C80', controller='416A8B',
              other='416A8B', power='EEAD32', storage='18A79A', lines='3697C1')


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def equipment(plane):
    # Reproduce the LBD rows in scripts/nine_rows.py directly from the box record.
    settings = DESIGN['layout']
    items = read('nine-boxes')['layouts']['flat']['items']
    rows = {'limiter':items[:4], 'brake':items[7:], 'drive':items[4:7]}
    bottom = 10.
    for key in settings['rows']:
        group = rows[key]
        low = min(b['centre'][1]-b['mm'][1]/2 for b in group)
        high = max(b['centre'][1]+b['mm'][1]/2 for b in group)
        for b in group:
            b['centre'][1] += bottom-low
            b['centre'][2] += (settings['offsetMm'] if key!='limiter' else 0)-plane
        bottom += high-low+settings['spacingMm']
    return items


def tile_boxes(grid):
    """Exact rectangular decomposition of one half of the retained cell union."""
    left = set(map(tuple,grid['cells']))
    while left:
        root = min(left)
        end = list(root)
        for axis in (2,1,0):
            while True:
                nxt = end[axis]+1
                a,b = (axis+1)%3,(axis+2)%3
                slab = set()
                for i in range(root[a],end[a]+1):
                    for j in range(root[b],end[b]+1):
                        v = list(root)
                        v[axis],v[a],v[b] = nxt,i,j
                        slab.add(tuple(v))
                if not slab<=left:
                    break
                end[axis] = nxt
        low = np.array(root)
        size = np.array(end)-low+1
        for delta in np.ndindex(tuple(size)):
            left.remove(tuple(low+delta))
        pitch = grid['stepMm']
        yield cq.Solid.makeBox(*(size*pitch),pnt=tuple(np.array(grid['originMm'])+
                               (low+grid['offsets'])*pitch))


def regions():
    grid = read('nine-region-trim')
    cells = list(tile_boxes(grid))
    left = cells[0].fuse(*cells[1:]).clean()
    check(left.isValid() and len(left.Solids())==1 and
          abs(left.Volume()-1e6*grid['perSideL'])<1e-4,'Storage volume')
    return left,left.mirror('YZ')


def sheet(points,faces):
    # No thickness is known. Retain open sheet boundaries and original triangles.
    surfaces = []
    for tri in faces:
        wire = cq.Wire.makePolygon([cq.Vector(*p) for p in points[tri]],close=True)
        surfaces.append(cq.Face.makeFromWires(wire))
    sewn = cq.Shell.makeShell(surfaces)
    check(len(sewn.Faces())==len(faces) and sewn.isValid(),'Panel topology')
    return sewn


def envelope(a,b,r):
    v = np.array(b)-a
    return cq.Solid.makeCylinder(r,float(np.linalg.norm(v)),tuple(a),tuple(v))


def inputs(profile):
    shape,kg = profile['name'],profile['frameCaseKg']
    surface = json.loads(subprocess.check_output(['node','cad/reference.js',shape],cwd=ROOT))
    def select(records):
        row, = [r for r in records if (r['shape'],r['kg'])==(shape,kg) and r.get('dt',.00025)==.00025]
        return row
    frame = select(read('nine-frame-store')['frames'])
    check(surface['plane']==frame['planeMm'] and surface['stature']==frame['statureMm']
          and np.allclose(surface['origin'],frame['originMm']),'Incompatible frames')
    path, = [r['model'] for r in read('posture-path')['cases'] if (r['profile'],r['kg'])==(shape,kg)]
    trial = select(read('nine-region-motion')['rows'])['trial']
    start = select(read('nine-hold-state')['rows'])['samples']['start']
    hold = select(read('nine-flex-hold')['rows'])['frozen']
    # Register external span endpoints at the original standing state.
    rot = np.array(frame['rotation'])
    check(abs(start['q'][2]-path['flat'])<1e-10,'Unexpected lower pitch')
    joint = np.array([0,*start['q'][:2]]) + rot.T@trial['body']['lowerCentre']
    anchors = [1000*(np.array([a[0],*path['anchor']])-joint) for a in hold['anchors']]
    spans = np.asarray(frame['segmentsMm'])
    ext = [(spans[i,1],anchor) for i,anchor in zip([2,10],anchors,strict=True)]
    lengths = [np.linalg.norm(a-b) for a,b in ext]
    check(abs(lengths[0]-lengths[1])<1e-6 and abs(lengths[0]-1000*start['paidM'])<10,
          'Unmatched exterior lines '+str(lengths))
    return surface,spans,ext,select(read('nine-ledger')['frames'])


def ledger(weights):
    cost,ledger = read('nine-trim-cost'), read('nine-ledger')
    priced = next(x for x in ledger['comparisons'] if x['drive']=='replacement' and x['brakeSource']=='catalogue')
    shared = ledger['shared']
    groups = [('drive','Drive pair',priced['driveNewUsd']),('brake','Brake pair',priced['brakeUsd']),
              ('limiter','Limiter pair',shared['limiterPair']['newUsd']),('power','Power',cost['priorPackUsd']),
              ('controller','Controller',None),('other','Other electronics',None),
              ('garment','Harness allowance',349.98),('frame','Wall support frame',None),
              ('contact','Wall contacts',None),('storage','Empty storage pair',cost['storagePairUsd']),
              ('lines','Line inventory',cost['lineUsd'])]
    mass = {k:sum(x['kg'] for x in read('nine-lateral')['boxes'] if x['key']==k)
            for k,_,_ in groups[:6]}
    mass.update(garment=ledger['harnessAllowanceKg'],frame=weights['frameKg'],
                contact=shared['rollers']['kg'],storage=read('nine-trim-stance')['addedKg'],lines=.82)
    reserve = cost['gearKg']-sum(mass.values())
    check(abs(reserve-weights['unassignedUpperKg'])<1e-8,'Mass does not reconcile')
    subtotal = round(sum(x[2] or 0 for x in groups),2)
    check(abs(subtotal+cost['paidUsd']-cost['otherWithPaidUsd']-cost['priorPackUsd'])<1e-6,
          'Estimate changed')
    return dict(rows=[dict(layer=k,label=l,kg=round(mass[k],6),usd=price) for k,l,price in groups],
                unassignedKg=round(reserve,6),modelKg=cost['gearKg'],paidUsd=cost['paidUsd'],
                pricedNewUsd=subtotal,withPaidUsd=round(subtotal+cost['paidUsd'],2),
                installedKg=None,completeUsd=None)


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


def build(profile,storage,out):
    tag = profile['name']
    surface,spans,ext,weights = inputs(profile)
    budget = ledger(weights)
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
    for box in equipment(surface['plane']):
        size = np.array(box['mm'])
        add(box['key']+'_'+str(box['index']),box['key'],
            cq.Solid.makeBox(*size,pnt=tuple(box['centre']-size/2)))
    for side,region in zip(('minusX','plusX'),storage,strict=True):
        add('storage_'+side,'storage',region)
    package = list(hard)
    for i,(a,b) in enumerate(spans):
        add('frame_'+str(i+1),'frame',envelope(a,b,DESIGN['layout']['serviceRadiusMm']))
        if i%8 in (5,7):
            add('tip_'+str(i+1),'contact',cq.Solid.makeSphere(
                DESIGN['layout']['contactMarkerMm'],tuple(b),angleDegrees1=-90))
    bounds = cq.Compound.makeCompound(list(hard.values())).BoundingBox()
    for i,(a,b) in enumerate(ext):
        add('line_'+str(i+1),'lines',envelope(a,b,5.5))
    # No internal frame pairs. They meet at the same nominal nodes.
    pairs = [(k,j) for i,k in enumerate(package) for j in list(hard)[i+1:]]
    gaps = sorted((hard[k].distance(hard[j]),k,j) for k,j in pairs)
    hits = []
    for gap,k,j in gaps:
        if gap>1e-5:
            break
        hits.append(dict(parts=[k,j],overlapMm3=round(hard[k].intersect(hard[j]).Volume(),3)))
    path = out/(tag+'.step')
    model.export(str(path))
    imported = cq.importers.importStep(str(path)).val()
    check(imported.isValid() and len(imported.Solids())==len(hard),'STEP round trip')
    glb(meshes,out/(tag+'.glb'))
    print(tag,len(hard),'solids',len(hits),'contacts',flush=True)
    return dict(statureMm=surface['stature'],planeMm=surface['plane'],
        layers=dict(Counter(m[1] for m in meshes)),stepSolids=len(hard),
        equipmentBoundsMm=[round(x,2) for x in (bounds.xlen,bounds.ylen,bounds.zlen)],
        packagePairsChecked=len(pairs),touchOrOverlap=hits,
        nearestFramePair=next(dict(mm=round(d,3),parts=[k,j]) for d,k,j in gaps if j.startswith('frame_')),
        ledger=budget)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE)
    out = parser.parse_args().out
    out.mkdir(parents=True,exist_ok=True)
    storage = regions()
    report = {p['name']:build(p,storage,out) for p in DESIGN['profiles']}
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf8')
