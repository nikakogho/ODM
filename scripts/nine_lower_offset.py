"""Uniform lateral pairs with a freely varying height and forward position."""
import argparse
from hashlib import sha256
import json
from math import cbrt,prod
from pathlib import Path
import subprocess

from scripts import nine_lower_map as base, nine_lower_map_solver as solve, nine_stock_scope as scope
from scripts import nine_leg_coverage as coverage

ROOT,read,require = base.ROOT,base.read,base.require
OUTPUT = 'project/nine-lower-offset.json'
LITRES = 1.90


def pair(data,mask):
    nx,ny,nz = data['dims']
    row, = [r for r in data['rows'] if r['shape']=='common' and r['mask']==mask]
    bits = int(row['blockedHex'],16)
    # Flip the right half in y,z to reuse the central-reflection solver for x reflection only.
    def flip(i):
        x,y,z = i%nx,i//nx%ny,i//(nx*ny)
        return i if x<nx//2 else x+nx*(ny-y-1+ny*(nz-z-1))
    blocked = [flip(i) for i in range(nx*ny*nz) if bits>>i&1]
    step = data['stepMm']
    result = solve.solve(data['dims'],blocked,step)['reflected']
    first,second = result['boxes']
    for k in ('lo','hi'):
        second[k][1:] = first[k][1:]
    for b in result['boxes']:
        b['centerMm'] = [o+step*(f+(l+h)/2) for o,f,l,h in
                         zip(data['originMm'],data['offsets'],b['lo'],b['hi'],strict=True)]
        b['halfMm'] = [step*(h-l)/2 for l,h in zip(b['lo'],b['hi'],strict=True)]
    return dict(mask=mask,**result)


WORKER = base.trim.prior.witness.WORKER.split('function replay(p,n)')[0]+(
    ROOT/'scripts/nine_lower_offset.js').read_text(encoding='utf8')


def representative():
    result = pair(read(base.OUTPUT),'guarded')
    require(result['litres']>=LITRES,'Changed representative')
    ratio = cbrt(LITRES/result['litres'])
    return [dict(centerMm=b['centerMm'],halfMm=[h*ratio for h in b['halfMm']]) for b in result['boxes']]


def records():
    rows = [r for r in base.trim.prior.records() if (r['clip'],r['frame']) not in base.MISSED]
    require(len(rows)==7178,'Different candidate set')
    return rows


def scan(rows):
    profiles = {r['id']:r for r in read('project/rig-profiles.json')['profiles']}
    args = dict(tasks=[profiles[k] for k in base.transfer.SHAPES],turns=[r['pose'] for r in rows],
                tests=dict(pair=representative()))
    result = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                                cwd=ROOT,text=True,timeout=300))
    for event in result['events']:
        rec = rows[event['index']]
        event.update(clip=rec['clip'],frame=rec['frame'],poseDigest=base.transfer.digest(rec['pose']))
    return result


def sources():
    pin = {}
    for study in (base,scope,coverage):
        current = study.sources()
        require(current==read(study.OUTPUT)['sources'],'Changed source '+study.OUTPUT)
        for k,v in current.items():
            require(pin.setdefault(k,v)==v,'Conflicting source')
    for k in (base.OUTPUT,scope.OUTPUT,coverage.OUTPUT,'scripts/nine_lower_offset.js','scripts/nine_lower_offset.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def summarize(rows,search):
    start = sources()
    data,inventory,clock = [read(s.OUTPUT) for s in (base,scope,coverage)]
    require(data['poses']==clock['rows'][-1]['poses']==734 and len(rows)==
            clock['completeFrames']-clock['rows'][-1]['recorded']==7178,'Changed coverage')
    require(clock['extra']==[list(v) for v in base.MISSED],'Changed added records')
    targets = [r for r in inventory['rows'] if r['carriedM'] in (10,32)]
    require(len(targets)==2,'Missing inventory')
    def compare(litres):
        return [dict(carriedM=r['carriedM'],idealWithin=r['sampledL'][0]<=litres,
                     sampledCount=sum(v<=litres for v in r['sampledL'][1:]),
                     coveredCount=sum(v<=litres for v in r['boundedL'][1:])) for r in targets]
    controls = [pair(data,k) for k in ('guarded','surface')]
    for v in controls:
        v['comparison'] = compare(v['litres'])
    chosen = representative()
    require(abs(sum(8*prod(v['halfMm']) for v in chosen)*1e-6-LITRES)<1e-10,'Wrong scaled volume')
    for item in search['events']:
        rec = rows[item['index']]
        require(rec['clip']==item['clip'] and rec['frame']==item['frame'] and
                item['poseDigest']==base.transfer.digest(rec['pose']),'Wrong omitted record')
    require(search['complete']==(not any(e['common'] for e in search['events'])),'Wrong stop status')
    tried = len(rows)*3 if search['complete'] else (3*search['events'][-1]['index']
            +base.transfer.SHAPES.index(search['events'][-1]['shape'])+1)
    delta = [sum(b['centerMm'][j] for b in chosen)/2-o for j,o in enumerate(data['originMm'])]
    require(start==sources(),'Changed inputs')
    return dict(sources=start,rows=controls,representative=chosen,representativeL=LITRES,
                comparison=compare(LITRES),shiftMm=delta,gridPoses=data['poses'],
                omittedFrames=len(rows),testedDrawingFrames=tried,search=search,
                scope='Pelvis-fixed x reflection only. Whole-cell controls use both meshes. '
                      'The extra frames test body crossings and unresolved containment only. '
                      'Centres relative to the standing hinge in mm.',
                extraHarness=None,extraEquipment=None,continuousClearance=None,loadedMotion=None,
                actualPacking=None,physicalFit=None)


def report():
    pin = sources()
    rows = records()
    result = summarize(rows,scan(rows))
    require(result['sources']==pin,'Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
