"""Same settled-state diagnostic, actual tight 1e-8 intervals; no source edits."""
import argparse,hashlib,time
from pathlib import Path
from scripts import artifact_json
from work import n09_swivel_settled_state as base


def run(folder,output):
    sidecar=output.with_suffix('.protocol.json')
    if output.exists() or sidecar.exists():raise ValueError('Fresh tight diagnostic required')
    source={str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    sidecar.write_text(artifact_json.dumps(dict(scope=__doc__,sources=source,actual_requested_tolerance=1e-8,physical_parameters_changed=False)),encoding='utf-8')
    stiff=base.old.base.probe.stiff;original=stiff.advance;calls=[]
    def advance(*args,**kwargs):
        if kwargs['tolerance']!=1e-7:raise ValueError('Expected diagnostic baseline tolerance')
        end,row=original(*args,**{**kwargs,'tolerance':1e-8});calls.append(row['requested_tolerance']);return end,row
    stiff.advance=advance
    try:result=base.run(folder,output)
    finally:stiff.advance=original
    result.update(tolerance_override_sources=source,actual_requested_tolerances=calls)
    result['passed'] &= calls==[1e-8]*4 and all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in source.items())
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.input,a.output)['passed'] else 1)
