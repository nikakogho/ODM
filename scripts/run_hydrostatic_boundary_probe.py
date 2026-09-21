"""Retain source-bound current-flux hydrostatic boundary diagnosis."""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import hydrostatic_boundary_probe as probe,artifact_json
from scripts.run_selected_regression import sources

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    before=sources();a.output.mkdir(parents=True)
    rows=[probe.probe(n,flux=f) for f in ('scalar','directional') for n in (4,8,16,32,64)]
    checks=dict(oracle_acceleration=all(r['maximum_acceleration_oracle_error_m_s2']<2e-5 for r in rows),
        oracle_gradient=all(r['maximum_gradient_oracle_error_per_s']<1e-8 for r in rows),sources_unchanged=before==sources())
    report=dict(diagnosis_verified=all(checks.values()),checks=checks,cases=rows,source_manifest=before,
        stationary_equilibrium_qualified=False,scope='Ten current-operator diagnostic cases; the verified boundary residual is a limitation, not a successful equilibrium.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({k:v for k,v in report.items() if k not in ('cases','source_manifest')})
    if not report['diagnosis_verified']:raise RuntimeError('Boundary diagnosis oracle failed')
