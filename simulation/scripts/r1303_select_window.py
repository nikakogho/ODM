"""Select explicit qualified cases without discarding their parent campaign."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.audit_r13_monolithic_campaign import audit,valid
from simulation.scripts.run_regression import manifest


def select(report,cases):
    cases=[tuple(c) for c in cases]
    if not cases or len(set(cases))!=len(cases): raise ValueError('Unique explicit case keys required')
    gates=audit([report])['gates']
    if not all(gates[k] for k in ('provenance','same_fixture_and_equations','unique_cases')):
        raise ValueError('Source-bound parent with unique cases required')
    if len({r['duration'] for r in report['rows']})!=1: raise ValueError('One common duration required')
    rows={tuple(r[k] for k in ('mesh','dt','root_tolerance_m_s')):r for r in report['rows']}
    if any(c not in rows or not valid(rows[c]) for c in cases): raise ValueError('Selected cases must exist, complete and replay exactly')
    result=copy.deepcopy(report); result['rows']=[copy.deepcopy(rows[c]) for c in cases]
    result['window_selection']=dict(selected=[list(c) for c in cases],excluded=[list(c) for c in rows if c not in cases],
                                    scope='Explicit numerical window only; excluded and failed cases remain in parent-report.json. Selection is not an accuracy pass.')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--report',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--case',action='append',nargs=3,metavar=('MESH','DT','ROOT'),required=True)
    args=p.parse_args()
    if args.output.exists(): p.error('Refusing overwrite')
    before=manifest(); raw=args.report.read_bytes(); fixture=(args.report.parent/'input-fixture.json').read_bytes()
    parent=json.loads(raw)
    if hashlib.sha256(fixture).hexdigest()!=parent['fixture_sha256']: p.error('Parent fixture digest mismatch')
    result=select(parent,[(int(m),float(dt),float(root)) for m,dt,root in args.case])
    result['window_selection'].update(parent_sha256=hashlib.sha256(raw).hexdigest(),selector_source_manifest=before,
                                      selector_sources_unchanged=before==manifest(),parent_unchanged=raw==args.report.read_bytes())
    if not result['window_selection']['selector_sources_unchanged'] or not result['window_selection']['parent_unchanged']:
        raise RuntimeError('Selection inputs or sources changed')
    args.output.mkdir(parents=True); (args.output/'parent-report.json').write_bytes(raw); (args.output/'input-fixture.json').write_bytes(fixture)
    (args.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result['window_selection'].items() if k!='selector_source_manifest'},indent=2))


if __name__=='__main__': main()
