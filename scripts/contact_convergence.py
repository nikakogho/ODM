"""Repeat the preattached 120 kg E04 fault comparison. No model edits."""
import argparse
import hashlib
import json
import math
import multiprocessing as mp
from pathlib import Path
import time

from scripts import contact_assisted_screen as screen


BASE = screen.ROOT / 'work/contact-convergence-v1'
PROTOCOL = BASE / 'protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
STEPS = PLAN['new_steps_s']
FAULT = 'dual_drive_power_loss'


class TimedAudit(screen.AuditWorld):
    """Record the model's own pre-integration sample times at every tick."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timing = dict(phase_s={self.phase: 0.}, injected_s=None,
                           peak_tension_s=0., end_s=None)

    def _step(self):
        old_peak = self.max_tension
        super()._step()
        self.timing['phase_s'].setdefault(self.phase, self.elapsed)
        if self.injected and self.timing['injected_s'] is None:
            self.timing['injected_s'] = self.elapsed
        if self.max_tension > old_peak:
            self.timing['peak_tension_s'] = self.elapsed
        if self.finished:
            self.timing['end_s'] = self.elapsed

    def result(self):
        result = super().result()
        result.summary['timing'] = self.timing
        return result


def write(path, row):
    with path.open('x', encoding='utf-8') as file:
        json.dump(row, file, indent=2, allow_nan=False)
        file.write('\n')


def simulate(dt, path):
    ref = json.loads((screen.ROOT / 'simulation/scenarios/e02_supported_reference.json').read_bytes())
    mass = math.fsum(item['mass_kg'] for item in json.loads(screen.PACKAGE.read_bytes())['components'])
    cfg = screen.config_for(ref, 'original', 120., mass)
    p = screen.inputs.p
    d, x, eyes, _ = p.prepare_reference(p.load_inputs(p.ROOT / 'scenarios/stage_12a1_shared_timeline.json'))
    row = screen.run_case(d, x, eyes, cfg, cfg['name'] + '-' + FAULT, FAULT, 2.5, dt,
                          world_class=TimedAudit)
    row['decision'] = screen.assess(row)
    write(path, row)
    print(dt, row['elapsed_s'], row['failure'], flush=True)


def compare(a, b):
    if not all(r and r['execution_completed'] for r in (a, b)):
        return dict(passed=False, reason='incomplete')
    x, y = a['summary'], b['summary']
    rise = abs(x['achieved_rise_m'] - y['achieved_rise_m'])
    peak = abs(x['maximum_tension_n'] - y['maximum_tension_n'])
    limits = PLAN['limits']
    checks = dict(
        same_inputs=a['inputs'] == b['inputs'],
        adjacent_steps=(a['dt_s'], b['dt_s']) in zip(STEPS, STEPS[1:]),
        both_pass=all(screen.assess(r)['reduced_pad_case_passed'] for r in (a, b)),
        aligned=all(r['fault_requested'] == FAULT and r['fault_time_s'] ==
                    r['summary']['timing']['injected_s'] ==
                    r['summary']['timing']['phase_s'].get('FAULT_STOP') == 2.5 for r in (a, b)),
        rise=rise <= limits['absolute_achieved_rise_difference_m'],
        peak=peak <= limits['absolute_peak_tension_difference_n'])
    return dict(checks=checks, passed=all(checks.values()), rise_difference_m=rise,
                peak_difference_n=peak)


def manifest():
    files = screen.source_manifest()
    for path in [PROTOCOL, Path(__file__).resolve()]:
        files[path.relative_to(screen.ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=False)
    before = manifest()
    paths = [out / f'{dt*1000:g}ms.json' for dt in STEPS]
    jobs = [mp.Process(target=simulate, args=(dt, path)) for dt, path in zip(STEPS, paths)]
    start = time.monotonic()
    try:
        for job in jobs:
            job.start()
        for job in jobs:
            job.join(max(0., start + 360 - time.monotonic()))
    finally:
        for job in jobs:
            if job.is_alive():
                job.terminate()
                job.join()
    rows = [json.loads(path.read_bytes()) if job.exitcode == 0 and path.exists() else None
            for job, path in zip(jobs, paths)]
    pairs = [compare(a, b) for a, b in zip(rows, rows[1:])]
    unchanged = before == manifest()
    report = dict(steps_s=STEPS, pairs=pairs, elapsed_s=time.monotonic()-start,
                  exit_codes=[job.exitcode for job in jobs], sources_unchanged=unchanged,
                  source_manifest=before, two_pair_agreement=unchanged and all(p['passed'] for p in pairs))
    write(out / 'summary.json', report)
    print(pairs, flush=True)
    return 0 if report['two_pair_agreement'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
