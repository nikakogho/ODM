"""Check the 25 kg comparison and recompute the line-load statistics at both masses."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts import allocated_cases, geared_screen as screen, light_gear_cases as cases

prior,ROOT,READ = cases.prior,cases.ROOT,cases.READ
require,base = prior.require,prior.base
low,runs = base.low,cases.runs
OUTPUT = 'project/light-gear.json'


def sources():
    require(screen.sources()==READ(screen.OUTPUT)['sources'],'Changed catalogue comparison')
    return {**screen.sources(),**allocated_cases.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest()
            for p in ('scripts/light_gear.py','scripts/gear_yaw.py',screen.OUTPUT,'project/traction-support.json',
                      'project/traction-ledger.json','project/drive-comparison.json')}}


def demand(raw,tr,cfg,side):
    frames = raw['frames']
    d = raw['inputs']['drive']
    radius,tail = d['capstan_radius_m'],d['tail_tension_n']
    require(radius==cfg['radiusM'] and tail==cfg['tailN'],'Changed load convention')
    speed,force = tr['speed_'+side],tr[side+'_n']
    ticks = [f['tick'] for f in frames]
    require(len(force)==ticks[-1]+1 and min(force)>tail,'Incomplete trace or changed sign')
    for x,key,factor in [(speed,'output_rad_s',radius),(force,'tension_n',1.)]:
        np.testing.assert_allclose(x[ticks],[f['lines'][side][key]*factor for f in frames],atol=1e-8)
    idx = speed[:-1]>cfg['thresholdMps']
    if not idx.any():
        return None
    torque = (force[:-1][idx]-tail)*radius
    travel = speed[:-1][idx]*raw['dt_s']
    # A distance fraction complements elapsed time around the rounded catalogue value.
    return dict(seconds=round(float(idx.sum()*raw['dt_s']),6),travelM=float(travel.sum()),
                lowNm=float(torque.min()),peakNm=float(torque.max()),
                travelMeanNm=float(np.dot(torque,travel)/travel.sum()),
                above20S=round(float((torque>20).sum()*raw['dt_s']),6),
                above20Fraction=float(travel[torque>20].sum()/travel.sum()))


def verify(cfg,person,start,before,plan):
    lower,upper = plan['lowerKg'],plan['upperKg']
    require(cfg['person']['mass_kg']==person and cfg['equipment']==dict(mass_kg=25.,lower_fraction=lower/25),
            'Changed wearer or carried distribution')
    control = dict(cfg,equipment=dict(mass_kg=30.,lower_fraction=.2))
    d = start['derived']
    require(low.DIGEST(control)==before['inputHash'] and low.DIGEST(cfg)==d['input_sha256']
            and d['total_mass_kg']==person+25 and abs(d['lower_mass_kg']-round(.55*person)-lower)<1e-9
            and abs(d['upper_mass_kg']-round(.45*person)-upper)<1e-9 and not d['old_motion_reused'],
            'Other change or incorrect mass allocation')


def lower_interval(total,lower,upper,assigned_lower,variable):
    # Low end keeps the existing upper items within budget. High end leaves
    # room for existing lower items. Unknown mass has no assigned position.
    slack = lower+upper-total
    low = max(0,lower-assigned_lower-slack)
    high = min(variable,lower-assigned_lower)
    return None if low>high else [low,high]


def allocation():
    drive = READ('project/drive-comparison.json')
    for path in ['project/traction-support.json','project/traction-ledger.json']:
        require(sha256((ROOT/path).read_bytes()).hexdigest()==drive['sources'][path],'Changed allowances')
    old = READ(screen.basket.OUTPUT)
    stock, = [r for r in old['stock'] if r['harness']=='EXPERT' and r['count']==1]
    mg,kg = screen.mg,screen.kg
    harness = stock['wornGrams']['M/L']*1000
    line = mg(old['lineKg'])
    rollers = mg(READ('project/traction-support.json')['rollersKg'])
    frame = mg(READ('project/traction-ledger.json')['archived']['frame']['kg'])
    require(frame+rollers==mg(old['supportKg']),'Different frame or roller mass')
    lower,upper = map(mg,(cases.PLAN['lowerKg'],cases.PLAN['upperKg']))
    spec = READ(screen.INPUT)
    rows = []
    for item,price in zip(spec['units'],READ(screen.OUTPUT)['integrated'],strict=True):
        total = mg(price['partialKg'])
        drive_mass = 2*mg(item['kg'])+mg(old['groups']['limiter']['kg'][0])+sum(
            mg(old['fixedKg'][k]) for k in ('power','controller','other'))
        require(price['seller']==item['seller'] and drive_mass+harness+line+frame+rollers==total,
                'Unmatched inventory')
        def interval(assigned,variable):
            values = lower_interval(total,lower,upper,assigned,variable)
            return None if values is None else list(map(kg,values))
        rows.append(dict(seller=item['seller'],partialKg=kg(total),unassignedKg=kg(upper+lower-total),
                         driveGroupKg=kg(drive_mass),
                         lowerLineWithFrameUpperKg=interval(harness+rollers,line),
                         lowerLineAndFrameKg=interval(harness+rollers,line+frame),
                         lowerSupportWithAllLineBelowKg=interval(harness+line,frame+rollers),
                         upperWithFrameKg=kg(drive_mass+frame)))
    return dict(harnessKg=kg(harness),lineKg=kg(line),frameKg=kg(frame),rollersKg=kg(rollers),
                lowerExcessKg=kg(harness+line-lower),lowerWithRollersKg=kg(harness+line+rollers),
                upperWithRollersBelowKg=kg(upper+lower-harness-line-rollers),rows=rows)


def yaw_resolution(raw,row):
    # Use the same even endpoints for every integration rule. Skip only the
    # trailing incomplete 40 ms interval, leaving the full prior audit intact.
    samples = {s['elapsed_i2_2c_s']:s for s in raw['samples']}
    frames = {f['elapsed_s']:f for f in raw['frames'] if f['elapsed_s']>=1.5}
    ends = np.array(base.trial.reference(row['kg'])['ends'])
    count = int((row['endS']-1.5+1e-8)/.04)
    times = np.array(sorted(frames))[:2*count+1]
    np.testing.assert_allclose(np.diff(times),.02,rtol=0,atol=1e-9)
    a = np.array([prior.measures(frames[t],samples[t],raw['inputs'],ends) for t in times])
    delta = a[2::2,1]-a[0,1]
    x,y,z = a[:-1:2,-1],a[1::2,-1],a[2::2,-1]
    def residual(step):
        return float(max(abs(delta-np.cumsum(step))))
    return dict(throughS=float(times[-1]),coarseNms=residual(.02*(x+z)),
                originalNms=residual(.01*(x+2*y+z)),simpsonNms=residual(.04/6*(x+4*y+z)),
                abovePriorCheck=row['yaw']['maxErrorNms']>=.003)


def run_set(folder,previous,study):
    identity = sources()
    hashes,grid,_ = runs.inputs()
    original = READ(prior.OUTPUT)
    cfg = READ(screen.OUTPUT)['loads']
    refs = {(r['kg'],r['sign'],r['dt']):r for r in original['rows']}
    old_demand = {(r['person'],r['sign'],r['dt'],r['side']):r for r in cfg['records']}
    stamp = READ(folder/'starts.json')
    require(stamp['plan']==study.PLAN and stamp['inputs']==hashes and stamp['sources']==study.sources(),
            'Changed comparison preflight')
    eligible = cases.cases.eligible(stamp['starts'])
    starts = {(s['kg'],s['dt']):s for s in stamp['starts']}
    offsets = [prior.prior.compare_starts(starts[s['kg'],s['dt']],s) for s in original['starts']
               if s['kg'] in eligible and s['dt']==min(cases.PLAN['steps'])]
    quiet,groups,rows,pairs = {},{},[],[]
    for task in sorted(grid,key=lambda j:abs(j[1][1][1])):
        person,sign,dt = key = task[1][1][:3]
        if person not in eligible:
            continue
        old,start = refs[key],starts[person,dt]
        prior_data,prior_trace = low.pulse.load(previous,'shared',task,hashes,prior.wide.sources())
        control = prior_data['raw']
        require(old['passed'] and old['continuous'] and low.DIGEST(control['frames'])==old['framesHash']
                and low.DIGEST(control['samples'])==old['sensorsHash'],'Changed 30 kg control')
        data,tr = low.pulse.load(folder,'shared',task,hashes,stamp['sources'])
        path = folder/'shared'/runs.name(task)
        audit = READ(path.with_suffix('.audit'))
        require(audit['initial']==start['points'] and audit['probe']['calls']==data['calls']
                and audit['raw']==sha256(path.read_bytes()).hexdigest(),'Contact evidence mismatch')
        raw = data['raw']
        verify(raw['inputs'],person,start,old,study.PLAN)
        if not sign:
            quiet[person,dt] = dict(prefix=runs.a.b.prefix(raw))
        row,outcome,_ = low.analyze(data,tr,dict(kg=person,sign=sign,dt=dt,mode='shared'),
                                    quiet[person,dt],start,None)
        require(row['appliedImpulseNms']==old['appliedImpulseNms'],'Different exposure')
        row['points'] = audit['probe']
        row['continuous'] = not row['points']['missingAny']
        row['previousFramesHash'] = old['framesHash']
        row['loads'] = {}
        for side in ('left','right'):
            before = demand(control,prior_trace,cfg,side)
            ref = old_demand[(*key,side)]
            require(ref['framesHash']==old['framesHash'] and
                    all(abs(before[k]-ref[k])<1e-9 for k in ['lowNm','peakNm','travelMeanNm','seconds']),
                    'Control differs from catalogue screen')
            row['loads'][side] = dict(before=before,after=demand(raw,tr,cfg,side))
        if row['executed']:
            row['settling'] = base.settling(raw)
            row['yaw'] = prior.audit(raw,row)
            row['resolution'] = yaw_resolution(raw,row)
        groups.setdefault((person,sign),{})[dt] = (row,tr,outcome)
        rows.append(row)
    require(set(groups)==set(product(eligible,(-1,0,1))) and len(rows)==6*len(eligible),'Incomplete grid')
    for (person,sign),results in groups.items():
        (a,x,u),(b,y,v) = [results[dt] for dt in cases.PLAN['steps']]
        full = low.nominal.baseline.pair(u,v)
        common = base.compare(x,y,min(a['throughS'],b['throughS']))
        pairs.append(dict(kg=person,sign=sign,common=common,full=full,
                          passed=a['passed'] and b['passed'] and full['agreement'],
                          continuous=a['continuous'] and b['continuous']))
    require(identity==sources() and hashes==runs.inputs()[0],'Changed sources')
    return dict(plan=study.PLAN,eligible=eligible,starts=stamp['starts'],
                offsets=offsets,rows=rows,pairs=pairs)


def report(folder,previous,allocated,yaw):
    identity = sources()
    bounds = allocation()
    require(bounds['lowerWithRollersKg']==allocated_cases.PLAN['lowerKg']
            and bounds['upperWithRollersBelowKg']==allocated_cases.PLAN['upperKg'],'Changed allocation')
    control = run_set(folder,previous,cases)
    revised = run_set(allocated,previous,allocated_cases)
    replay = READ(yaw/'stages.json')
    require(replay['script']==identity['scripts/gear_yaw.py'],'Different replay')
    rows = {(s['mode'],s['sign'],s['dt']):s for s in replay['rows']}
    require(len(rows)==len(replay['rows'])==8,'Missing stage evidence')
    for mode,study in [('proportional',control),('allocated',revised)]:
        for row in study['rows']:
            if row['kg']==120 and row['sign']:
                audit = rows.pop((mode,row['sign'],row['dt']))
                require(all(audit[k]==row[k] for k in ('framesHash','sensorsHash'))
                        and audit['n']==row['yaw']['n'] and audit['stages']==row['points']['calls']*4//5,
                        'Different stage replay')
                row['stages'] = audit
    require(not rows and identity==sources(),'Changed sources or stage mismatch')
    return dict(sources=identity,allocation=bounds,proportional=control,allocated=revised)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['folder','previous','allocated','yaw','output']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    study = report(args.folder,args.previous,args.allocated,args.yaw)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(study,fp,indent=2,allow_nan=False)
        fp.write('\n')
