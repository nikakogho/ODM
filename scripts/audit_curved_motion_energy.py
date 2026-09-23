import argparse,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.compare_curved_motion_campaign import energy_growth_audit
from scripts.run_selected_regression import sources

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',nargs='+',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in a.inputs}}
    before=snapshot();rows=[dict(file=str(f),**energy_growth_audit(json.loads(f.read_text()))) for f in a.inputs]
    report=dict(all_passed=all(r['passed'] for r in rows),cases=rows,source_manifest=before,sources_unchanged=before==snapshot())
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print(rows)
