"""Can frozen equal payouts produce the required static lateral split?"""
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path

from scripts.nine_lateral_split import ROOT, OUTPUT as BASE, read, require
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port

OUTPUT = 'project/nine-lateral-law.json'
ENTRY = 'project/entry-inputs.json'
# First floor record at 12 s, paid length in metres. Verify against the
# associated archive hashes with verify_raw before publishing.
PAID = {(60,250):2.701760290055817, (60,500):2.7017602901560727,
        (120,250):2.5152202300502284, (120,500):2.515220230166527}


def verify_raw(short,tall):
    for row in read(BASE)['rows']:
        kg,step = row['kg'],round(1e6*row['dt'])
        folder = short if kg==60 else tall
        raw = (Path(folder)/str(kg)/f'floor-{step}.json').read_bytes()
        require(sha256(raw).hexdigest()==row['floorHash'],'Changed floor archive')
        first = json.loads(raw)[0]
        require(first[0]*row['dt']==12 and first[8]==row['hold']['pullN']
                and first[11]==PAID[kg,step], 'Changed hold')


def calculate(row, gap, cable):
    h = row['hold']
    paid = PAID[row['kg'],round(1e6*row['dt'])]
    require(h['s']==12 and h['footN']==0 and 0<paid<5 and gap>0,'Invalid hold')
    pull = h['pullN']
    def port(span):
        return cable_energy_port(paid,span,0.,0.,cable['ea_n'],
            cable['termination_stiffness_n_per_m'],cable['damping_n_s_per_m'],
            cable['termination_damping_n_s_per_m'])
    k = port(paid)['stiffness_n_per_m']
    span = paid+pull/k
    depth = span*h['wallN']/(2*pull)
    height = sqrt(span**2-gap**2-depth**2)
    error = 2*pull*height/span-h['weightN']
    require(abs(error)<.01, 'Poor static reconstruction')
    cases = []
    for ref in row['cases']:
        d = ref['necessaryShiftMm']/1000
        diff = ref['requiredVerticalDifferenceN']
        spans = [sqrt(height**2+depth**2+(gap-s*d)**2) for s in (-1,1)]
        pulls = [port(l)['tension_n'] for l in spans]
        forces = [t*height/l for t,l in zip(pulls,spans,strict=True)]
        actual = forces[1]-forces[0]
        require(min(pulls)>0 and (actual*d<0 if d else actual==diff==0),
                'Unexpected unilateral response')
        cases.append(dict(momentKgMm=ref['momentKgMm'],necessaryShiftMm=1000*d,
            requiredVerticalDifferenceN=diff,actualVerticalDifferenceN=actual,
            spansM=spans,pullsN=pulls,shiftedVerticalN=forces,
            weightResidualN=sum(forces)-h['weightN'],
            signCompatible=actual*diff>0 or actual==diff==0))
    return dict(kg=row['kg'],dt=row['dt'],floorHash=row['floorHash'],paidM=paid,
                stiffnessNPerM=k,spanM=span,heightM=height,depthM=depth,
                centeredWeightResidualN=error,cases=cases)


def report():
    base = read(BASE)
    inputs = read(ENTRY)['endpoints']
    files = [BASE,ENTRY,'scripts/nine_lateral_law.py',
             'simulation/src/odm_sim/stage12a2_energy_ports.py']
    sources = {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}
    gap = base['anchorHalfM']-base['eyeHalfM']
    rows = [calculate(r,gap,inputs[str(r['kg'])]['cable']) for r in base['rows']]
    return dict(sources=sources,rows=rows,scope='Static inference at 12 s. Centered '
                'force projection approximated from tension and wall reaction. '
                'Equal paid lengths, zero rates, fixed height and depth, no rotation.',
                dynamicBalance=None,physicalFit=None)


if __name__=='__main__':
    import sys
    verify_raw(*sys.argv[1:])
    with (ROOT/OUTPUT).open('x',encoding='utf8',newline='\n') as file:
        json.dump(report(),file,indent=2,allow_nan=False)
        file.write('\n')
