"""Pair survey mass, stature and frozen box positions in the unloaded flat-foot screen."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from math import cos, hypot, sin
from pathlib import Path

from scipy.optimize import brentq

from scripts import nine_depth as depth, nine_depth_close as close

b, read, require, load = depth.b, depth.b.read, depth.require, depth.load
OUTPUT = 'project/nine-depth-stance.json'
PROFILES = 'project/rig-profiles.json'
MASSES = ('paired', '60', '120')
PACKS = ('nominal', 'allowance')


def sources():
    from scripts import nine_depth_inputs as inputs
    pins = {}
    for study in (depth, close, inputs):
        current = study.sources()
        require(current == read(study.OUTPUT)['sources'], 'Changed comparison inputs')
        pins.update(current)
        pins[study.OUTPUT] = sha256((b.ROOT/study.OUTPUT).read_bytes()).hexdigest()
    pins['scripts/nine_depth_stance.py'] = sha256(Path(__file__).read_bytes()).hexdigest()
    return pins


@dataclass(frozen=True)
class Frame:
    angle: float
    leg: float
    frame_moment: float
    carried_above: float
    box_mass: float
    y: float
    z: float
    gravity: float
    spring: float
    limit: float
    gear: float
    fraction: float

    def margin(self, kg, stature, plane):
        # Sum signed first moments about the hip. The two lower contributions
        # stay separate as the mass changes. Only the nine boxes translate.
        require(60 <= kg <= 120 and stature > 0 and plane > 0, 'Outside comparison')
        low = self.fraction*kg + 7.01
        y = self.y + .28*((1-self.fraction)*kg + self.carried_above - self.box_mass)
        z = self.z - self.box_mass*plane/1000
        require(hypot(y, z)*self.gravity < self.spring, 'Check pitch uniqueness')

        def upper(a):
            return y*sin(a) + z*cos(a)
        def residual(a):
            return self.gravity*upper(a) - self.spring*(a-self.angle)

        angle = brentq(residual, self.angle-self.limit, self.angle+self.limit, xtol=1e-14)
        require(abs(residual(angle)) < 1e-8, 'Pitch error')
        required = 1000*(upper(angle) + low*self.leg + self.frame_moment)/(kg+self.gear)
        require(required < 55*stature/640, 'Check front edge')
        return required + 25*stature/640


def templates():
    # Cross every survey row with all nine archived frame geometries. Avoid
    # inventing a mapping from stature or body mass to a frame or a foot.
    raw = read(load.study.cases.d.p.OUTPUT)['cases']
    heights = {p['id']:p['stature'] for p in read(PROFILES)['profiles']}
    planes = b.inventory()['planesMm']
    parts, total = depth.inventory()
    pack_y, pack_z = depth.pack.pack_position('short')
    require(planes['short'] == 155, 'Unexpected reference plane')
    check = read(depth.OUTPUT)['rows']
    frames = {k:[] for k in PACKS}
    errors, by_case = [], {}
    for name, study in zip(PACKS, (depth.pack, load), strict=True):
        rows = [r for r in read(study.OUTPUT)['rows'] if r['pairKg'] == depth.PAIR]
        require(len(rows) == 9, 'Missing archived cases')
        delta = 0 if name == 'nominal' else depth.pack.ALLOWANCE-depth.pack.pack_mass()
        y = sum(w*v/1000 for w,v,_ in parts) + delta*pack_y
        z = sum(w*v/1000 for w,_,v in parts) + delta*(pack_z+.155)
        for row in rows:
            k, shape = row['kg'], row['shape']
            original, = [r['model'] for r in raw if (r['model']['kg'],r['profile']) == (k,shape)]
            if name == 'nominal':
                cfg, m, _, _ = load.study.transfer(k, shape)
                frac = cfg['person']['lower_fraction']
                require(frac == .55 and original['flat'] == m.flat, 'Changed body split')
                def forward(v):
                    return v[0]*sin(m.flat)+v[1]*cos(m.flat)
                leg = -forward(original['lower'])
                moment = -(k+30-m.upperMass)*forward(m.lower) - (k*frac+7.01)*leg
                by_case[k,shape] = m, leg, moment, frac
            m, leg, moment, frac = by_case[k,shape]
            gear = row['gearKg']
            require(abs(gear - (30 + depth.PAIR-7 + depth.pack.pack_mass()
                                - depth.pack.ALLOWANCE + delta)) < 1e-9, 'Wrong equipment mass')
            carried = m.upperMass - (1-frac)*k + gear-30
            f = Frame(m.flat, leg, moment, carried, total+delta, y, z, m.gravity,
                      m.spring, m.limit, gear, frac)
            frames[name].append(f)
            errors.append(abs(f.margin(k, heights[shape], planes[shape])-row['heelMm']))
            if name == 'nominal' and (k,shape) == (60,'short'):
                errors.extend(abs(f.margin(k, heights[shape], r['planeMm'])-r['heelMm']) for r in check)
    require(len(errors) == 25 and max(errors) < 1e-8, 'Lost static controls')
    return frames, max(errors)


def replay(rows):
    turns = [r['pose'] for r in close.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    scenes = close.evaluate([r['profile'] for r in rows], turns)
    require(len(scenes) == len(rows) == 64 and len(turns) == 25, 'Missing paired records')
    require(all(s['depth']+10 == r['planeMm'] and s['change'] == r['lower']
                and all(len(s[g]) == 27 for g in close.GRIDS)
                for s, r in zip(scenes, rows, strict=True)), 'Changed order or settings')
    archive = read(close.OUTPUT)['all']['all']
    masks = {}
    for off in close.OFFSETS:
        require(close.compare(scenes, range(27), False, off) == archive[str(off)],
                'Changed equipment or harness results')
        gear, harness = set(), set()
        for i, draw in enumerate(scenes):
            for g in close.GRIDS:
                for scene in draw[g]:
                    if close.hits(scene, off, 'lower'):
                        gear.add(i)
                    if scene['lower']['hits']:
                        harness.add(i)
        masks[off] = gear, harness
    return masks


def evaluate(rows, frames, masks, mass):
    all_rows = set(range(len(rows)))
    by_setting, candidates, clear = {}, set(), set()
    for off in close.OFFSETS:
        gear, harness = masks[off]
        margins = [[f.margin(r['kg'] if mass=='paired' else int(mass), r['profile']['stature'],
                             r['planeMm']-10+off) for f in frames] for r in rows]
        low = [min(v) for v in margins]
        high = [max(v) for v in margins]
        failed = {i for i,v in enumerate(low) if v <= 0}
        viable = all_rows - gear - failed
        candidates.update(viable)
        clear.update(viable - harness)
        by_setting[str(off)] = dict(minMm=min(low), maxSpreadMm=max(e-v for v,e in zip(low,high,strict=True)),
            failAny=len(failed), failAll=sum(v <= 0 for v in high), gear=len(gear), harness=len(harness),
            gearAndStance=len(viable), allClear=len(viable - harness))
    return dict(offsets=by_setting, anyGearAndStance=len(candidates), anyAllClear=len(clear))


def report():
    from scripts import nine_depth_inputs as inputs
    pin = sources()
    rows = inputs.paired()
    survey = read(inputs.OUTPUT)
    require(all(v == survey[k] for k,v in inputs.aggregate(rows).items()), 'Changed survey')
    frames, error = templates()
    masks = replay(rows)
    cases = {k:{mass:evaluate(rows, frames[k], masks, mass) for mass in MASSES} for k in PACKS}
    require(pin == sources(), 'Changed evidence')
    return dict(sources=pin, drawings=len(rows), seed=survey['seed'], controls=25, maxErrorMm=error,
                frames=9, gearKg={k:frames[k][0].gear for k in PACKS},
                scope='Zero pull. Actual survey pairing plus independent 60 and 120 kg stress cases. '
                      'Stature-scaled synthetic sole. Same assumed body split and segment centres. '
                      'Each case evaluated using each of nine earlier frame mass distributions.',
                counting='Count a drawing if the heel margin is positive in every frame, and the '
                         'specified surfaces stay clear on both meshes at all 27 poses with lower bands. '
                         'Any means at least one of the three offsets per drawing in hindsight.',
                cases=cases, loadedMotion=None, physicalFit=None, measuredHeel=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
