"""Source-bound analytic versus assembled full-weight equilibrium report."""
import argparse,json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scripts import supported_weight_fixture as fixture
from experiments import variational_hybrid as h


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=list(Path('experiments').glob('*.py'))+[Path(__file__),Path('scripts/supported_weight_fixture.py')]+list(Path('simulation/src/odm_sim').rglob('*.py'))
    def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    manifest=sources();rows=[]
    for cells in (1,2,4,8):
        m,env,s,expected=fixture.fixture(cells);matrix,mobility,g,acc,target=h.system(m,s,env);brake=g[:,1];response=np.linalg.solve(matrix,brake);reaction=-float(brake@acc)/(brake@response);residual=matrix@(acc+response*reaction)
        rows.append(dict(cells=cells,**expected,brake_reaction_nm=reaction,maximum_force_residual=float(np.max(abs(residual))),maximum_acceleration_residual=float(np.max(abs(acc+response*reaction)))))
    report=dict(rows=rows,source_manifest=manifest,sources_unchanged=manifest==sources(),scope='Analytic central-strap static weight fixture only; no retrieval, rotational stability, safety factor or hardware qualification',passed=all(row['maximum_force_residual']<2e-8 for row in rows))
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='source_manifest'},indent=2))


if __name__=='__main__':main()
