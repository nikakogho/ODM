"""Source-frozen fresh vertical operating point, retaining refusal reports."""
import argparse,hashlib,json,sys,time
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import vertical_hold_initializer as initializer,receiver_design_inputs as inputs,receiver_initial_state as initial,artifact_json
from scripts.component_layout_inputs import unique
from scripts.run_selected_regression import sources

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','input','bounds','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.design,a.input,a.bounds)}}
    before=snapshot();model,design=inputs.parse(a.design.read_bytes());_,_,doc=initial.parse(a.input.read_bytes(),model)
    bounds=json.loads(a.bounds.read_text(),object_pairs_hook=unique);old=artifact_json.dumps(asdict(model));started=time.perf_counter()
    output,report=initializer.solve(model,doc,bounds)
    report.update(sources_unchanged=before==snapshot(),model_unchanged=old==artifact_json.dumps(asdict(model)),source_manifest=before,elapsed_s=time.perf_counter()-started)
    report['accepted']=bool(report['accepted'] and report['sources_unchanged'] and report['model_unchanged'])
    a.output.mkdir(parents=True)
    for name,value in (('design.json',design),('candidate-initial.json',output),('summary.json',report)):
        (a.output/name).write_text(artifact_json.dumps(value),encoding='utf-8')
    print({k:report[k] for k in ('accepted','solver_success','rhs_calls','variables','rank_scaled','sources_unchanged','model_unchanged','elapsed_s')})
    print(dict(before_failed=report['before']['failed_targets'],after_failed=report['after']['failed_targets']))
    if not report['accepted']:raise SystemExit(1)
