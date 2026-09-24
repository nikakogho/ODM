"""Persist both successive re-tension comparisons, retaining coarse failure."""
import argparse,hashlib,json
from pathlib import Path
from scripts.compare_resolved_cable_campaign import compare
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--coarse',type=Path,required=True);p.add_argument('--refined',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[a.coarse/f'retension-16-{f}.json' for f in (.4,.2)]+[a.refined/f'retension-16-{f}.json' for f in (.1,.05,.025)]
    def manifest():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    before=manifest();traces=[json.loads(f.read_text()) for f in files]
    rows={'coarse_retained_failure':compare(*traces[:2]),'refined_0.1_0.05':compare(*traces[2:4]),'refined_0.05_0.025':compare(*traces[3:5])}
    passed=all(t['passed'] for t in traces[2:]) and all(rows[k]['passed'] for k in rows if k.startswith('refined'))
    report=dict(refined_passed=passed and before==manifest(),comparisons=rows,source_manifest=before,sources_unchanged=before==manifest(),scope='Fixed 16-segment 100 ms case, 201 sampled states and first crossing per segment only.')
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print(rows)
    raise SystemExit(0 if report['refined_passed'] else 1)
