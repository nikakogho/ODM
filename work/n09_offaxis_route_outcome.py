"""Classify the independently minimized state without calling it route success."""
from pathlib import Path
import argparse,hashlib,json
from scripts import artifact_json
from work import n09_branch_matrix_probe as loader,n09_offaxis_audit as audit,n09_direct_clearance as clearance


def main():
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh route classification required')
    saved=json.loads(args.state.read_text());old,m,e,_,_=loader.load(args.fixture)
    if not saved['converged'] or not saved['sources_unchanged'] or saved['protocol']['sources']!=loader.cp.a.source_manifest():raise ValueError('Source-bound converged state required')
    if saved['protocol']['fixture_sha256']!=hashlib.sha256(args.fixture.read_bytes()).hexdigest():raise ValueError('Exact fixture required')
    contact=audit.metrics(m,e,saved);screen=clearance.inspect(dict(input=old['input'],model=old['model'],state=dict(drive=dict(q=saved['q']))))
    result=dict(contact=contact,clearance=screen,intended_guided_route_preserved=contact['has_guide_contact'],
        physical_escape_demonstrated=False,dynamic_retention_qualified=False,
        interpretation='Optimization found a supported equilibrium without guide contact; optimizer steps are not a physical escape trajectory. Geometry screen is proxy-only.',
        sources=loader.cp.a.source_manifest(),inputs={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in (args.fixture,args.state,Path(__file__),Path(audit.__file__),Path(clearance.__file__))})
    args.output.mkdir();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('contact','sources','inputs')}))


if __name__=='__main__':main()
