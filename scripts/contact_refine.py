"""One smaller timestep for the existing 120 kg fixed wall-height diagnostic."""
import argparse
import hashlib
import json
import multiprocessing as mp
from pathlib import Path

from scripts import contact_passive as study


ROOT = study.screen.ROOT
PROTOCOL = ROOT / 'work/contact-refine-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
BASELINE = ROOT / PLAN['baseline']


def saved():
    raw = BASELINE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PLAN['baseline_sha256']:
        raise ValueError('Changed baseline')
    data = json.loads(raw)
    if not data['sources_unchanged'] or not data['active_reproduced']:
        raise ValueError('Unverified baseline')
    if PLAN['limits'] != study.PLAN['limits'] or study.sources() != data['source_manifest']:
        raise ValueError('Changed limits or source files')
    row, = [r for r in data['fixed']
            if r['kg'] == PLAN['person_kg'] and r['dt_s'] == PLAN['saved_dt_s']]
    if not row['matched_start'] or not row['held_offset']:
        raise ValueError('Unverified reference trajectory')
    return row


def compare(old, new):
    pair = study.pair(old, new)
    if not new['execution_completed']:
        return pair
    a, b = (r['summary']['height_check'] for r in (old, new))
    checks = pair['checks']
    checks.update(
        steps=[old['dt_s'], new['dt_s']] == [PLAN['saved_dt_s'], PLAN['new_dt_s']],
        person=old['kg'] == new['kg'] == PLAN['person_kg'],
        same_start=all(old[k] == new[k] for k in (
            'name', 'initialization_hash', 'initial_frame_hash')),
        same_offset=a['offset_m'] == b['offset_m'],
        fixed_height=all(h['evaluations'] == h['expected'] and
                         h['maximum_error_m'] <= PLAN['limits']['fixed_height_error_m']
                         for h in (a, b)))
    pair['agreement'] = all(checks.values())
    return pair


def worker(pipe):
    with pipe:
        pipe.send(study.simulate((PLAN['person_kg'], PLAN['new_dt_s'], 'fixed', None)))


def run_once():
    ctx = mp.get_context('spawn')
    receive, send = ctx.Pipe(duplex=False)
    process = ctx.Process(target=worker, args=(send,))
    process.start()
    send.close()
    try:
        with receive:
            if receive.poll(800):
                return receive.recv()
            return dict(execution_completed=False, failure='800 s limit')
    finally:
        process.join(timeout=1)
        if process.is_alive():
            process.terminate()
            process.join()


def hashes():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (PROTOCOL, BASELINE, Path(__file__).resolve())}


def report():
    before = hashes()
    old = saved()
    new = run_once()
    unchanged = before == hashes() and old == saved()
    pair = compare(old, new)
    return dict(scope=PLAN['scope'], hashes=before, sources_unchanged=unchanged,
                reference=old, refined=new, comparison=pair,
                numerical_agreement=unchanged and pair['agreement'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output
    if out.exists():
        parser.error('Fresh output file required')
    data = report()
    with out.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(data['comparison'])
