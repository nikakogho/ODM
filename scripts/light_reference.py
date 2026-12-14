"""Rebuild centred references, keeping the upper equipment mass at 24 kg."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import packed_results as packed

balance = packed.balance
cargo = balance.pitch.cargo
model, pb, controls = cargo.model, cargo.pb, cargo.controls
ROOT = model.ROOT
OUTPUT = 'project/light-reference.json'
PEOPLE = (60, 80, 120)


def hashes():
    files = ['scripts/light_reference.py', packed.OUTPUT, 'project/drive-comparison.json']
    return {**packed.hashes(), **{s: sha256((ROOT/s).read_bytes()).hexdigest() for s in files}}


def config(kg, gear):
    if gear == 40:
        return cargo.configuration(kg)
    if gear != 30:
        raise ValueError('Unplanned gear mass')
    cfg = model.screen.config_for(model.read(model.REFERENCE), 'original', float(kg), gear)
    cfg['person']['lower_fraction'] = .55
    cfg['equipment']['lower_fraction'] = .2
    return model.inputs.validate(cfg)


def prepare(job):
    kg, gear = job
    read = model.read
    # Only the 40 kg controls have archived hashes. A 30 kg run is new.
    prior = dict(read(controls.PRIOR), rows=cargo.matched_controls() if gear == 40 else [])
    cfg = config(kg, gear)
    with patch.object(controls.start, 'BASE', controls.start.reference(), create=True), \
            patch.object(model, 'read', lambda path: prior if path==controls.PRIOR else read(path)), \
            patch.object(model, 'configuration', return_value=cfg):
        row = controls.control(kg)
        if (row['reproduced'] != (gear==40) or abs(row['upperKg']-(kg*.45+24))>1e-8 or
                abs(row['lowerKg']-(kg*.55+gear-24))>1e-8):
            raise ValueError('Wrong reference or allocation')
        check = pb.control(row)
        if check['positionErrorM']>5e-6 or max(check['shareError'],check['pitchErrorRad'])>.0002:
            raise ValueError('Static reference diverged')
        print(kg, gear, row['setting']['share'], row['line']['paid'], flush=True)
        return dict(gear=gear, reference=row, check=check)


def report():
    before = hashes()
    jobs = [(w,t) for w in PEOPLE for t in (40,30)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(prepare, jobs, timeout=900))
    if hashes()!=before:
        raise ValueError('References changed')
    return dict(sources=before, rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    report_data = report()
    with parser.parse_args().output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(report_data,indent=2,allow_nan=False),file=stream)
