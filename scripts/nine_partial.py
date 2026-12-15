"""Compare the final two static support fractions on the short 60 kg model.

Run python -B -m scripts.nine_partial from the project root. JSON goes to
stdout. The slip path has no clock or velocities. One reverse increment
checks path dependence. These states need not occur in a moving return.
"""
import json

from scripts import nine_weighted_cases as cases


STEPS = 200
MU = .3


def inverse(m, cfg, reading, position, step):
    # Keep the position out of the inference. It is used only for scoring.
    inv = cases.study.inv
    roots = inv.estimate(m, cfg, reading, step)['pitch']
    good = inv.feasible(roots)
    offsets = [1000*(r['positionM']-position) for r in good]
    return dict(stepDeg=step, roots=len(roots), feasible=len(good),
                uniqueWithWall=len(good)==1 and good[0]['wallN']>0,
                positionErrorMm=offsets)


def compare(case):
    cfg, m, _, match = cases.prepare(case)
    drive = cases.drive
    anchor = cases.load.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    path = list(drive.slip.solve(m, MU, STEPS))
    cases.require(len(path)==STEPS+1, 'Changed support grid')

    def sample(i, q):
        share = i/STEPS
        paid, pull, _ = drive.prior.equal.line.measure(m, q, share, cfg['cable'], dx)
        if i==STEPS:
            cases.require(paid==match and q['ground']==0, 'Full reference changed')
        reading = dict(paidMm=paid*1000, pullN=pull, loadN=q['ground'])
        position = drive.slip.location(m, q)
        cases.require(abs(position-q['s'])<1e-9, 'Inconsistent foot position')
        # The solver records a direction even at zero floor force. This is
        # never a stationary reading with positive support. At the friction
        # limit a static inversion alone cannot distinguish slip from stick.
        mode = 'slide' if q['direction'] else 'stick'
        checks = [inverse(m, cfg, reading, position, step) for step in (.01, .005)]
        observation = dict(reading, mode=mode)
        stop = None
        try:
            cases.study.target('pitch', m, cfg, observation)
        except cases.study.NoEstimate as exc:
            stop = str(exc)
        return dict(index=i, lineShare=share, **reading,
                    changeFromMatchMm=1000*(paid-match), pivot=q['mode'],
                    slipStep=mode, signedSlipMm=1000*q['delta'],
                    horizontalN=q['horizontal'], frictionLimitN=MU*q['ground'],
                    stationaryReading=mode=='stick' and q['ground']>0,
                    inversion=checks, targetStop=stop, finalEstimateMm=observation.get('estimateMm'))

    rows = [sample(i, path[i]) for i in (STEPS-1, STEPS)]
    # Reversing the share increment starts at a different sole location.
    # Keep this control separate from both original outbound samples.
    reverse = drive.slip.advance(m, (STEPS-1)/STEPS, MU, path[-1]['s'])
    return dict(case=case, gearKg=m.gearKg, matchM=match, rows=rows,
                reverseFromFull=sample(STEPS-1, reverse))


def report():
    return dict(kg=60, shape='short', steps=STEPS, friction=MU,
                path='Increasing line support plus one reverse step. Static inversion ignores the motion gate.',
                cases=[compare(case) for case in cases.CASES])


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
