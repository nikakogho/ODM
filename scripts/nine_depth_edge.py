"""Vary only the synthetic rear edge in the paired zero-pull comparison."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_depth_inputs as inputs, nine_depth_stance as stance

ROOT, read, require = inputs.ROOT, inputs.read, inputs.require
OUTPUT = 'project/nine-depth-edge.json'
OFFSET = 10


def sources():
    pin = stance.sources()
    require(pin == read(stance.OUTPUT)['sources'], 'Changed stance inputs')
    files = (stance.OUTPUT, stance.PROFILES, 'scripts/sole_mesh.js', 'scripts/nine_depth_edge.py')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def contrast():
    # Use the lowest ring of each dense mesh, excluding the wider upper outline.
    code = """
    const {feet}=require('./scripts/sole_mesh'), {profiles}=require('./project/rig-profiles');
    const result=['short','light'].map(id=>feet(profiles.find(p=>p.id===id),64).map(foot=>{
      const floor=Math.min(...foot.map(v=>v[1]));
      return -Math.min(...foot.filter(v=>v[1]===floor).map(v=>v[2]));
    }));
    process.stdout.write(JSON.stringify(result));
    """
    meshes = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,timeout=30))
    stature = {r['id']:r['stature'] for r in read(stance.PROFILES)['profiles']}
    reaches = {key:25*stature[key]/640 for key in ('short','light')}
    for pair, expected in zip(meshes, reaches.values(), strict=True):
        require(len(pair)==2 and all(abs(v-expected)<1e-9 for v in pair), 'Unexpected heel drawing')
    gap = reaches['light']-reaches['short']
    require(gap == 2.34375, 'Changed contrast')
    return reaches, gap


def compare(margins, reaches, gap):
    # A positive displacement is forward. This subtracts the same distance
    # from every margin, leaving all other geometry and mass moments fixed.
    low = [min(v) for v in margins]
    high = [max(v) for v in margins]
    required = [reach-v for reach,v in zip(reaches,low,strict=True)]
    require(min(required)>0 and min(reaches)>gap>0, 'Check direction of support')
    baseline = {i for i,v in enumerate(low) if v<=0}
    def moved(shift):
        failed = {i for i,v in enumerate(low) if v<=shift}
        return dict(shiftMm=shift, minMm=min(low)-shift, failAny=len(failed),
                    failAll=sum(v<=shift for v in high), newlyFail=len(failed-baseline),
                    recovered=len(baseline-failed))
    return dict(requiredReachMm=inputs.stats(required),
                marginMm=inputs.stats(low), maxSpreadMm=max(z-a for a,z in zip(low,high,strict=True)),
                rearward=moved(-gap), original=moved(0.), forward=moved(gap))


def evaluate(rows, frames, mass, gap, old):
    margins = [[f.margin(r['kg'] if mass=='paired' else int(mass), r['profile']['stature'],
                         r['planeMm']) for f in frames] for r in rows]
    result = compare(margins, [r['drawing']['heelMm'] for r in rows], gap)
    original = result['original']
    require(all(original[k]==old[k] for k in ('failAny','failAll'))
            and abs(original['minMm']-old['minMm']) < 1e-9
            and abs(result['maxSpreadMm']-old['maxSpreadMm']) < 1e-9, 'Lost 10 mm control')
    return result


def report():
    pin = sources()
    previous, survey = read(stance.OUTPUT), read(inputs.OUTPUT)
    rows = inputs.paired()
    require(all(survey[k]==v for k,v in inputs.aggregate(rows).items())
            and previous['drawings']==len(rows)==64 and previous['seed']==survey['seed'],
            'Changed survey or standing depth')
    frames, error = stance.templates()
    require(previous['controls']==25 and error<1e-8 and
            all(len(group)==previous['frames']==9 and
                all(f.gear==previous['gearKg'][pack] for f in group) for pack,group in frames.items()),
            'Changed static templates')
    reaches, gap = contrast()
    results = {}
    for pack in stance.PACKS:
        results[pack] = {}
        for mass in stance.MASSES:
            old = previous['cases'][pack][mass]['offsets'][str(OFFSET)]
            results[pack][mass] = evaluate(rows,frames[pack],mass,gap,old)
    require(pin == sources(), 'Changed inputs during comparison')
    return dict(sources=pin, seed=survey['seed'], drawings=len(rows), frames=previous['frames'],
                controls=previous['controls'], maxErrorMm=error, gearKg=previous['gearKg'],
                offsetMm=OFFSET, profileReachMm=reaches, contrastMm=gap,
                drawnReachMm=survey['drawing']['heelMm'], cases=results,
                scope='Zero pull. Only the rear edge moves. Positive shift is forward. '
                      'The 10 mm standing equipment adjustment stays fixed for each drawing.',
                counting='For each drawing the rear reach from joint depth must exceed the largest '
                         'required reach over all nine frames. Equality fails. failAny counts drawings '
                         'failing at least one frame. failAll counts drawings failing all nine. '
                         'Switches use failAny against the original edge within the same drawing.',
                measuredHeel=None, loadedMotion=None, physicalFit=None, populationCoverage=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
