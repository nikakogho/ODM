"""Compare relative pull changes with the commanded travel using matched virtual trips."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_same_request as cases

b,require,prior,f = cases.b,cases.require,cases.prior,cases.f
recovery = prior.bias.recovery
OUTPUT = 'project/nine-warning.json'
TIMES = list(range(22000,22801,100))


def sources():
    k = 'scripts/nine_warning.py'
    return {**cases.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def load(path,ref):
    data = b.read(path)
    trace = data['trip']['trace']
    require(recovery.digest(trace)==ref['motion']['traceHash'] and
            recovery.digest(trace[:221])==ref['motion']['prefixHash'],'Changed trace')
    if ref.get('rawHash'):
        require(sha256(path.read_bytes()).hexdigest()==ref['rawHash'],'Changed run')
    return data


def summarize(layout,kind,job,data,base,match):
    motion = recovery.summary(data,base,job)
    trip = data['trip']
    if kind=='same':
        label = 'original' if layout=='shortOriginal' else layout
        require(data['layout']==label and data['matchM']==match and
                data['deltaMm']==cases.delta_mm(job[2]),'Changed relative request')
        request = data['deltaMm']
    else:
        request = data['observed']['estimateMm']-1000*match
    points = trip['trace'][220:229]
    require([round(p['s']*1000) for p in points]==TIMES and trip['end']>=22.8,'Missing common samples')
    series = [dict(ms=t,pullN=p['pullN'],drop=1-p['pullN']/points[0]['pullN'],loadN=p['loadN'])
              for t,p in zip(TIMES,points,strict=True)]
    result = motion['load']
    return dict(layout=layout,kind=kind,kg=job[0],dt=job[2],requestMm=request,
                traceHash=motion['traceHash'],prefixHash=motion['prefixHash'],
                initialN=trip['initialLoadN'],endS=trip['end'],stop=trip['stop'],
                final=result and result['endFraction'],minimum=result and result['minFraction'],series=series)


def collect(stance,bias,revised,infer,same=None):
    rows = []
    archive = b.read(prior.bias.OUTPUT)['rows']
    for pair in b.read(recovery.OUTPUT)['pairs']:
        variant = pair['variant']
        branch = 0. if variant=='original' else 1.9
        shape,kg = pair['shape'],pair['kg']
        name = shape+variant.capitalize()
        match = f.geometry((kg,shape,.0005,branch))[3]
        for run in pair['runs']:
            dt = run['dt']
            job = (kg,shape,dt,branch)
            base = load(f.filename(stance,job),dict(motion=run['measured']))
            require(base['observed']==run['observation'],'Changed observation')
            rows.append(summarize(name,'exact',job,base,base,match))
            record, = [x for x in archive if (x['kg'],x['variant'],x['dt'])==(kg,variant,dt)]
            for ref in record['motion'] or []:
                error = ref['biasMm']
                if error:
                    data = load(f.filename(bias/str(error),job),ref)
                    rows.append(summarize(name,str(error),job,data,base,match))
            if same and name=='shortOriginal':
                rows.append(summarize(name,'same',job,b.read(f.filename(same/'original',job)),base,match))
    control = b.read(prior.OUTPUT)
    extra = b.read(cases.ref.OUTPUT)['rows']
    match = control['calibration']['matchM']
    for group in control['results']:
        dt = group['dt']
        job = (120,'short',dt,1.9)
        direct, = [x for x in group['rows'] if not x['biasMm']]
        base = load(f.filename(revised/'revised'/'0',job),direct)
        for ref in group['rows']:
            error = ref['biasMm']
            data = load(f.filename(revised/'revised'/str(error),job),ref)
            rows.append(summarize('revised',str(error) if error else 'exact',job,data,base,match))
        estimated, = [x for x in extra if x['dt']==dt]
        for method,ref in estimated['results'].items():
            data = load(f.filename(infer/method/'0',job),ref)
            rows.append(summarize('revised',method,job,data,base,match))
        if same:
            rows.append(summarize('revised','same',job,b.read(f.filename(same/'revised',job)),base,match))
    return rows


def assess(rows):
    # Use only earlier short-model examples at the coarser step to set bands.
    train = {r['kind']:r for r in rows if r['layout']=='shortEarlier' and r['dt']==.0005}
    def bands(field):
        low,mid,high = [field(train[k]) for k in ('2','exact','-2')]
        require(low<mid<high,'Reference order changed')
        return [(low+mid)/2,(mid+high)/2]
    requested = bands(lambda r:r['requestMm'])
    drops = [bands(lambda r:r['series'][i]['drop']) for i in range(1,len(TIMES))]
    def classify(x,band):
        return -1 if x<band[0] else 1 if x>band[1] else 0
    scores = []
    for r in rows:
        base, = [q for q in rows if (q['layout'],q['dt'],q['kind'])==(r['layout'],r['dt'],'exact')]
        require(r['prefixHash']==base['prefixHash'],'Lost matched approach')
        signals = []
        for j,band in enumerate(drops,1):
            x,y = r['series'][j],base['series'][j]
            dp,df = x['pullN']-y['pullN'],x['loadN']-y['loadN']
            signals.append(dict(ms=x['ms'],pullDeltaN=dp,loadDeltaN=df,
                                opposite=dp*df<0,band=classify(x['drop'],band)))
        scores.append(dict(command=classify(r['requestMm'],requested),signals=signals))
    return dict(requestBandsMm=requested,dropBands=drops,scores=scores)


def separation(rows):
    # Can any pair of ordered cutoffs separate the three groups? Require
    # the reference returns to sit strictly between the two fault examples.
    def bounds(group,i):
        values = [r['series'][i]['drop'] for r in group]
        return [min(values),max(values)]
    out = []
    for dt in cases.STEPS:
        for kg in (120,None):
            pool = [r for r in rows if r['dt']==dt and (kg is None or r['kg']==kg)]
            exact = [r for r in pool if r['kind']=='exact']
            shortfall = [r for r in pool if r['kind']=='2' and r['kg']==120]
            stopped = [r for r in pool if r['stop']]
            completed = [r for r in pool if not r['stop']]
            require(all(r['final']>.99 for r in exact) and
                    all(r['final']<.9 for r in shortfall),'Changed comparison groups')
            for i,t in enumerate(TIMES[1:],1):
                a,c,z = [bounds(g,i) for g in (shortfall,exact,stopped)]
                finished = bounds(completed,i)
                out.append(dict(dt=dt,kg=kg,ms=t,shortfall=a,exact=c,stopped=z,completed=finished,
                           stopGap=z[0]-finished[1],reverseGap=finished[0]-z[1],
                           gap=min(c[0]-a[1],z[0]-c[1])))
    return out


def report(stance,bias,revised,infer,same):
    pin = sources()
    require(cases.sources()==b.read(same/'identity.json'),'Stale equal requests')
    rows = collect(stance,bias,revised,infer,same)
    require(len(rows)==30 and sources()==pin,'Changed sample')
    return dict(sources=pin,rows=rows,comparison=assess(rows),ranges=separation(rows),validatedWarning=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stance','bias','revised','infer','same','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    data = report(args.stance,args.bias,args.revised,args.infer,args.same)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
