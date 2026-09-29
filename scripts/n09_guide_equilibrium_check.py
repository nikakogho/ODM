"""Source-bound loaded contact equilibrium comparison, not motion qualification."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from work.n09_route_development import guide_equilibrium as reference
from scripts import artifact_json


def compare(a,b):
    if any(not x['passed'] or not x['completed'] or not x['sources_unchanged'] for x in (a,b)):raise ValueError('Complete balanced source-frozen equilibria required')
    if a['sources']!=b['sources'] or a['guides']!=b['guides']:raise ValueError('Same physical source and guide required')
    ma={k:v for k,v in a['model'].items() if k not in ('cells','mesh_offsets','mesh_fractions')}
    mb={k:v for k,v in b['model'].items() if k not in ('cells','mesh_offsets','mesh_fractions')}
    if ma!=mb or a['q'][6]!=b['q'][6] or not np.array_equal(a['points'][0],b['points'][0]) or not np.array_equal(a['points'][-1],b['points'][-1]):raise ValueError('Same material law and fixed boundaries required')
    checks={}
    for key in ('endpoint_force_N','outlet_force_N','guide_reaction_N'):
        x=np.asarray(a[key]);y=np.asarray(b[key]);error=float(np.linalg.norm(x-y));limit=2.+.005*max(np.linalg.norm(x),np.linalg.norm(y))
        checks[key]=dict(error_N=error,limit_N=float(limit),passed=error<=limit)
    return dict(passed=all(x['passed'] for x in checks.values()),checks=checks,
        meshes=[a['model']['cells'],b['model']['cells']],orders=[a['quadrature_order'],b['quadrature_order']],
        scope='Static support/endpoint load vectors only; not motion, groove retention, pressure or historical nodal gates')


def campaign(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);rows={}
    for cells,order in ((8,16),(16,16),(32,16),(48,16),(48,32)):
        key=f'local{cells}-q{order}';row=reference.run(cells,4,order);rows[key]=row
        (output/(key+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
    checks={f'space-{a}-{b}':compare(rows[f'local{a}-q16'],rows[f'local{b}-q16']) for a,b in ((8,16),(16,32),(32,48))}
    checks['quadrature-16-32']=compare(rows['local48-q16'],rows['local48-q32'])
    result=dict(comparisons=checks,finest_passed=checks['space-32-48']['passed'] and checks['quadrature-16-32']['passed'],
        driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Static load comparison, not full N09')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    result=campaign(args.output);print(result)
    raise SystemExit(0 if result['finest_passed'] else 1)
