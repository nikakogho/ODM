"""Record the exact isolated development engine binary and upstream revision."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
import mujoco
ROOT=Path(__file__).resolve().parents[2]


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite engine provenance')
    package=Path(mujoco.__file__).parent; upstream=ROOT/'.experimental/mujoco'
    git=lambda *args: subprocess.check_output(['git','-C',str(upstream),*args],text=True).strip()
    report={'upstream_url':'https://github.com/google-deepmind/mujoco','upstream_commit':git('rev-parse','HEAD'),
            'upstream_status':git('status','--porcelain'),'python':platform.python_version(),'executable':sys.executable,
            'mujoco_version':mujoco.__version__,'integrators':list(mujoco.mjtIntegrator.__members__),
            'packages':{d.metadata['Name']:d.version for d in importlib.metadata.distributions()},
            'binaries':{str(f.relative_to(package)):hashlib.sha256(f.read_bytes()).hexdigest() for f in package.rglob('*') if f.suffix in ('.dll','.pyd')},
            'scope':'Experimental local development build; not accepted simulator dependency.'}
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
