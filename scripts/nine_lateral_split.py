"""Necessary static side balance at the observed 12-second suspended hold."""
import argparse
from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-lateral-split.json'
SHORT = 'project/nine-short-stock.json'
TALL = 'project/nine-light-landing.json'
BODY = 'project/nine-stock-motion.json'
SIDE = 'project/nine-lateral.json'
FIXTURE = 'simulation/configs/contact-fixture-v1.json'


def read(path):
    return json.loads((ROOT/path).read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sources():
    paths = [SHORT, TALL, BODY, SIDE, FIXTURE, 'scripts/nine_lateral_split.py',
             'scripts/nine_short_stock.py', 'scripts/nine_stock_motion.py',
             'scripts/nine_tall.py', 'scripts/nine_lateral.py', 'scripts/contact_rows.py',
             'scripts/wide_contact_cases.py', 'scripts/foot_response.py', 'scripts/timed_floor.py',
             'project/nine-row-motion.json', 'project/nine-tall-motion.json']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def arms():
    # Recover geometry only. Do not call either integrator.
    from scripts import nine_short_stock as short
    tall = short.stock
    cfg,_,_ = short.lighter('revised')
    with tall.static.profile(120):
        alt,_,_ = tall.lighter('revised')
    def half(points):
        left, right = points
        require(abs(left[0]+right[0]) < 1e-10 and right[0] > 0
                and all(abs(a-b)<1e-10 for a,b in zip(left[1:],right[1:],strict=True)),
                'Asymmetric pair')
        return (right[0]-left[0])/2
    eyes = [half([c['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')])
            for c in (cfg,alt)]
    ends = [half(short.model.load.p.pitch.floor.frame.g.a.base.trial.reference(kg)['ends'])
            for kg in (60,120)]
    require(abs(eyes[0]-eyes[1])<1e-10 and abs(ends[0]-ends[1])<1e-10
            and ends[0] > eyes[0] > 0, 'Changed anchor or eye spacing')
    return eyes[0], ends[0], read(FIXTURE)['roller_half_width_m']


def split(hold, total, moment, a, anchor, b):
    """Project only static lateral force and the two out-of-plane moments.

    At fixed pose, horizontal balance requires equal tensions. A translated
    idealization below relaxes pose and the line law, keeping vertical and
    wall totals. These are necessary reactions, not a full solution.
    """
    weight, wall = hold['weightN'], hold['wallN']
    gravity = -weight/total*moment/1000
    delta = -gravity/a
    shift = (anchor-a)*delta/weight
    yaw = wall*a*delta/(weight*b)
    vertical = [(weight+s*delta)/2 for s in (-1,1)]
    normals = [(wall+s*yaw)/2 for s in (-1,1)]
    # Preserve both row totals and side sums with a nonnegative 2x2 split.
    points = [[row*side/wall for side in normals] for row in
              (hold['weakRowN'],wall-hold['weakRowN'])]
    require(min(vertical)>=0 and min(v for r in points for v in r)>=0,
            'Projected split exceeds unilateral limits')
    require(abs((anchor-a)*delta-shift*weight)<1e-10 and abs(a*delta+gravity)<1e-10
            and abs(b*yaw-a*wall*delta/weight)<1e-10, 'Balance error')
    return dict(momentKgMm=moment, gravityNm=gravity, fixedAligned=moment==0,
                fixedPullPairN=[hold['pullN']]*2, fixedResidualNm=gravity,
                fixedWallN=[wall/2,wall/2],
                requiredVerticalDifferenceN=delta, necessaryShiftMm=1000*shift,
                projectedVerticalN=vertical, projectedWallN=normals,
                projectedWeakStrongN=points, translatedEquilibrium=None)


def row(folder, kg, shape, ref, landing, moment, geometry):
    dt = ref['dt']
    def load(name, digest):
        raw = (folder/str(kg)/f'{name}-{round(dt*1e6)}.json').read_bytes()
        require(sha256(raw).hexdigest()==digest,'Changed '+name+' record')
        return json.loads(raw)
    raw = load('revised',ref['rawHash'])
    floor = load('floor',landing['floorHash'])
    body = raw['body']
    total = body['totalKg']
    result = raw['result']
    trip = result['trip']
    require(raw['case']=='revised' and raw['order']=='LBD' and raw['stepMm']==10
            and raw['planeMm']==(155 if kg==60 else 160)
            and result['job']==[kg,shape,dt,1.9] and body==ref['body'] and ref['availableEachM']==5
            and body['upperCentre'][0]==body['lowerCentre'][0]==0
            and result['gearKg']==ref['gearKg'] and abs(total-kg-ref['gearKg'])<1e-9
            and landing['rawHash']==ref['rawHash'] and not trip['stop']
            and trip['end']==24 and trip['prefixChecked']==481, 'Changed replay')
    prior = read('project/nine-row-motion.json' if kg==60 else 'project/nine-tall-motion.json')
    older, = [v for v in prior['rows'] if v['dt']==dt and v.get('kg',60)==kg
              and v['case']=='revised']
    old = older['body']
    for k in ('upperCentre','upperInertia'):
        require(all(abs(a-b)<1e-10 for a,b in zip(old[k],body[k],strict=True)), 'Upper change')
    require(abs(old['upperKg']-body['upperKg'])<1e-10
            and abs(old['lowerKg']-body['lowerKg']-3.28)<1e-10, 'Changed inventory')
    top = raw['ascent']['trace'][-1]
    observed, = [s for s in trip['trace'] if s['s']==12]
    require(all(observed[k]==top[k] for k in ('s','wallN','gapMm','loadN','pullN'))
            and top['mode']=='free' and top['gapMm']>0 and top['loadN']==0
            and 0<top['weakN']<=top['wallN']/2 and top['pullN']>0
            and max(abs(top['speed']),abs(top['lowerRate']))<1e-6, 'Unmatched hold')
    hold = dict(s=12,wallN=top['wallN'],pullN=top['pullN'],footN=top['loadN'],
                gapMm=top['gapMm'],speed=top['speed'],lowerRate=top['lowerRate'],
                weightN=trip['weightN'],weakRowN=top['weakN'])
    require(len(floor)==round(12/dt)+1 and all(x[0]==round(12/dt)+i for i,x in enumerate(floor))
            and (floor[0][2],floor[0][5],floor[0][8])==(0,hold['wallN'],hold['pullN'])
            and isclose(hold['weightN']/total,9.80665,abs_tol=1e-10), 'Wrong observation')
    first = next(x for x in floor if x[2]>0)
    minimum = min((x for x in floor if 22<=x[0]*dt<23),key=lambda x:x[5])
    require(first[0]==landing['firstTick']
            and abs(minimum[5]-landing['support'][0]['minWallN'])<1e-8,
            'Different contact windows')
    def event(x):
        return dict(s=x[0]*dt,footN=x[2],wallN=x[5],pullN=x[8],sideBalance=None)
    return dict(kg=kg,shape=shape,gearKg=ref['gearKg'],dt=dt,rawHash=ref['rawHash'],
                floorHash=landing['floorHash'],hold=hold,firstContact=event(first),
                minimumTransferWall=event(minimum),cases=[split(hold,total,m,*geometry)
                for m in (0.,moment,-moment)])


def report(short,tall):
    pin = sources()
    from scripts import nine_lateral as lateral
    audit = read(SIDE)
    require(audit==lateral.report(), 'Changed box moment')
    moment = fsum(i['kg']*i['xMm'] for i in audit['boxes'])
    require(abs(moment-65.8)<1e-9 and moment==audit['lateralKgMm'],'Unexpected offset')
    geometry = arms()
    rows = []
    for kg,shape,folder,name in ((60,'short',short,SHORT),(120,'tall',tall,TALL)):
        data = read(name)
        for key,digest in data['sources'].items():
            require(sha256((ROOT/key).read_bytes()).hexdigest()==digest,'Changed input '+key)
        for dt in (.00025,.0005):
            entry, = [r for r in data['rows'] if r['dt']==dt]
            if kg==60:
                ref,landing = entry,entry['landing']
            else:
                ref, = [r for r in read(BODY)['rows'] if r['dt']==dt]
                landing = entry
            rows.append(row(Path(folder),kg,shape,ref,landing,moment,geometry))
    require(pin==sources(),'Changed study inputs')
    return dict(sources=pin,lateralKgMm=moment,eyeHalfM=geometry[0],anchorHalfM=geometry[1],
                wallHalfM=geometry[2],rows=rows,scope='Necessary static side balance only. '
                'The hypothetical translation relaxes the individual line law and the '
                'tension sum. Forces are ordered negative x, positive x.',
                dynamicBalance=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--short',required=True,type=Path)
    parser.add_argument('--tall',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.short,args.tall)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
