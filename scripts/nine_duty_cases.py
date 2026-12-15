"""Instrument the existing contact experiment on the uninterrupted 24 s trip."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_contact as contact

cases, read, ROOT, require = contact.cases, contact.read, contact.ROOT, contact.require
ports = cases.heavy.cases.power.ports


def sources():
    pin = contact.sources()
    require(pin==read(contact.OUTPUT)['sources'],'Changed contact experiment')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest()
                      for k in (contact.OUTPUT,'scripts/nine_duty_cases.py')}}


def filename(folder,kg,dt):
    return folder/f'duty-{kg}-{round(dt*1e6)}.json'


def run(job):
    folder,kg,policy,dt,setup,target = job
    original, replay = ports.axis_update, cases.study.r.run
    records = []

    def observe(self,s,axis,tension,brake_fraction,bus_voltage,h):
        result = original(self,s,axis,tension,brake_fraction,bus_voltage,h)
        port = result['energy_port']
        drive = s.i21.a5b.drive
        torque = (tension-drive.tail_tension_n)*drive.capstan_radius_m
        angle = port['angle_rad']
        require(h==dt and abs(torque*angle-port['load_work_j'])<1e-11
                and abs(angle/dt-port['mean_omega_rad_per_s'])<1e-10,'Changed load port')
        hold = sum(u['duration_s'] for u in port['segments'] if u['mode']=='HOLD')
        records.append((float(torque),float(angle),float(result['dc_power']),float(hold)))
        return result

    def trip(key):
        with patch.object(ports,'axis_update',observe):
            return replay(key)

    with patch.object(cases.study.r,'run',trip):
        cases.run(job)
    require(len(records)==round(24/dt),'Missing intervals')
    raw = cases.MODELS[kg].cases.filename(cases.path(folder,kg,policy),'revised',dt)
    reference, = [r for r in read(contact.OUTPUT)['rows']
                  if (r['kg'],r['dt'],r['policy'])==(kg,dt,policy)]
    require(sha256(raw.read_bytes()).hexdigest()==reference['rawHash']
            and sha256(raw.with_suffix('.observation.json').read_bytes()).hexdigest()
            ==reference['observationHash'],'Changed motion')
    with filename(folder,kg,dt).open('x',encoding='utf8') as output:
        json.dump(records,output,allow_nan=False,separators=(',',':'))


def generate(folder):
    pin = sources()
    folder.mkdir()
    jobs = []
    for kg in cases.MODELS:
        cases.path(folder,kg,'slower').mkdir()
        setup = cases.prepare(kg)
        target = cases.light.cases.experiment.targets(setup)[cases.light.cases.K]
        jobs.extend((folder,kg,'slower',dt,setup,target) for dt in cases.STEPS)
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Changed simulation inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
