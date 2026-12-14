"""Compare both recorded steps against the original fixed-frame climb."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from scripts import slower_climb as trial

run,READ,require = trial.run,trial.READ,trial.require


def sources():
    return {**trial.sources(),'scripts/slower_report.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def check_trace(data,r,requested):
    frames = data['frames']
    samples = {s['elapsed_i2_2c_s']:s for s in data['samples']}
    require(run.prior.DIGEST(frames)==r['framesHash'] and set(samples)=={f['elapsed_s'] for f in frames},
            'Different saved states')
    require(data['summary']['maximum_rise_m']==r['peakRiseM'] and
            data['summary']['achieved_rise_m']==r['riseM'],'Different solver maxima or final rise')
    height = frames[0]['com_m'][1]
    for f in frames:
        s = samples[f['elapsed_s']]
        require(f['com_m']==s['com_m'] and f['com_velocity_m_per_s']==s['com_velocity_m_per_s']
                and abs(s['rise_m']-(f['com_m'][1]-height))<1e-10,'Different motion samples')
    maximum = max(s['desired_vertical_speed_m_per_s'] for s in samples.values())
    peak = max(f['com_m'][1]-height for f in frames)
    require(abs(maximum-requested)<1e-12 and -1e-10<=r['peakRiseM']-peak<.0001
            and abs(frames[-1]['com_m'][1]-height-r['riseM'])<1e-10
            and r['endS']==frames[-1]['elapsed_s'] and r['endS']<=14,'Check speed, rise and deadline')
    require(r['contact']['calls']==r['ticks']*5+3 and r['sent']==2*r['ticks'],'Incomplete audit')
    return dict(requestMps=maximum,observedMps=max(f['com_velocity_m_per_s'][1] for f in frames),
                peakM=peak,samplesHash=run.prior.DIGEST(data['samples']))


def report(folder,original):
    identity = sources()
    require(READ(folder/'identity.json')==trial.sources() and READ(original/'identity.json')==run.sources(),
            'Different simulation sources')
    results = []
    old = READ(run.OUTPUT)['pairs']
    for m,k in product(run.PLAN['modes'],run.PLAN['kg']):
        p = trial.compare(folder,m,k)
        control, = [v for v in old if v['kg']==k and v['mode']==m]
        for a,b,d in zip(control['runs'],p['runs'],p['changes'],strict=True):
            path = f"{m}-{k}-{round(d['dt']*1e6)}.json"
            d['original'] = check_trace(READ(original/path)['raw'],a,run.PLAN['speed'])
            d['slower'] = check_trace(READ(folder/path)['raw'],b,trial.SPEED)
            require(a['framesHash']!=b['framesHash'],'Identical trajectories')
        del p['previous']  # The reference here is the matched fixed frame.
        results.append(p)
        if len(results)==1 and not p['improved']:
            break
    require(identity==sources(),'Changed inputs')
    return dict(sources=identity,originalMps=run.PLAN['speed'],requestMps=trial.SPEED,
                allImproved=len(results)==6 and all(v['improved'] for v in results),pairs=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','original','output'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder,args.original)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,separators=(',',':'))
        fp.write('\n')
