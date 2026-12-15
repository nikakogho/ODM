"""Single contact-triggered change to the clock of a virtual return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import pi, sin
from pathlib import Path
from unittest.mock import patch

from scripts import nine_row_heavy_motion as heavy, nine_row_motion as light

ROOT, require, read = heavy.ROOT, heavy.require, heavy.read
study = light.cases.study
STEPS = light.cases.STEPS
POLICIES = ('matched','slower')
MODELS = {60:light,120:heavy}


def sources():
    pins = {}
    for study_module in MODELS.values():
        upstream = study_module.sources()
        require(read(study_module.OUTPUT)['sources']==upstream,'Changed reference')
        for name,digest in upstream.items():
            require(pins.setdefault(name,digest)==digest,'Conflicting sources')
    for name in (heavy.OUTPUT,light.OUTPUT,'scripts/nine_contact_cases.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


def phase(t, first):
    """Clock and derivative. Advance at half rate at 25 ms and recover by 300 ms."""
    if first is None or t<=first or t>=first+.30:
        return t,1.
    u = t-first
    if u<=.05:
        scale,span,x,offset = -.5,.05,u,0.
    else:
        scale,span,x,offset = .1,.25,u-.05,-.0125
    # Integral of sin^2(pi*x/span) from zero to x.
    integral = x/2-span*sin(2*pi*x/span)/(4*pi)
    return t+offset+scale*integral, 1+scale*sin(pi*x/span)**2


def path(folder,kg,policy):
    return folder/f'{kg}-{policy}'


def prepare(kg):
    return (light.cases if kg==60 else heavy.cases.static).prepare('revised')


def run(job):
    folder,kg,policy,dt,setup,target = job
    engine = MODELS[kg].cases
    replay = study.r.run
    trigger = dict(contactS=None,actionS=None,commandS=None,loadN=None)
    loads = []

    def timed(key):
        original,advance,request = study.r.schedule,study.r.floor.advance,study.r.drive.request
        tick = 0
        active = False

        def schedule(t,start,old):
            nonlocal active
            require(t==tick*dt,'Shifted schedule')
            first = trigger['contactS'] if policy=='slower' else None
            clock,scale = phase(t,first)
            active = clock!=t or scale!=1.
            if active and trigger['actionS'] is None:
                trigger['actionS'] = t
            length,rate = original(clock,start,old)
            return length,rate*scale

        def observed(*args):
            nonlocal tick
            out,values = advance(*args)
            t = tick*dt
            if t>=12 and trigger['contactS'] is None and values['floor']>0:
                require(values['mode']!='free' and t+.30<22,'Different approach window')
                trigger.update(contactS=t,loadN=values['floor'])
            if trigger['contactS'] is not None and len(loads)<round(.25/dt):
                loads.append(values['floor'])
            tick += 1
            return out,values

        def command(*args):
            if active and trigger['commandS'] is None:
                trigger['commandS'] = (tick-1)*dt
            return request(*args)

        with patch.object(study.r,'schedule',schedule),patch.object(study.r.floor,'advance',observed), \
             patch.object(study.r.drive,'request',command):
            return replay(key)

    dest = path(folder,kg,policy)
    with patch.object(study.r,'run',timed):
        engine.run((dest,'revised',dt,setup,target))
    measurement = dict(trigger=trigger,loadsN=loads)
    with engine.filename(dest,'revised',dt).with_suffix('.observation.json').open('x',encoding='utf8') as stream:
        json.dump(measurement,stream,allow_nan=False)
    print(kg,policy,dt,trigger,sum(loads)*dt,flush=True)


def generate(folder):
    pin = sources()
    setups = {kg:prepare(kg) for kg in MODELS}
    targets = {kg:light.cases.experiment.targets(v)[light.cases.K] for kg,v in setups.items()}
    folder.mkdir()
    for kg in MODELS:
        for policy in POLICIES:
            path(folder,kg,policy).mkdir()
    jobs = [(folder,kg,p,dt,setups[kg],targets[kg]) for dt in sorted(STEPS)
            for kg in MODELS for p in POLICIES]
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Changed study inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
