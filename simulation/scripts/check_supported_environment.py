"""Fail early on the wrong interpreter/dependencies before long regressions."""
import argparse
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import re
import sys

LOCK=Path(__file__).resolve().parents[1]/'requirements-supported-release.txt'

def pins(text):
    result={}
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        if not re.fullmatch(r'[A-Za-z0-9_-]+==[0-9][A-Za-z0-9.+_-]*',line):raise ValueError('Exact dependency pin required')
        name,version=line.split('==');name=name.lower().replace('_','-')
        if name in result:raise ValueError('Duplicate dependency')
        result[name]=version
    if not result:raise ValueError('Empty dependency lock')
    return result

def inspect(expected,lookup=metadata.version,python_version=None):
    python_version=python_version or platform.python_version();rows={}
    for name,wanted in expected.items():
        try:actual=lookup(name)
        except metadata.PackageNotFoundError:actual=None
        rows[name]=dict(expected=wanted,actual=actual,matched=actual==wanted)
    return dict(python=python_version,python_supported=python_version.startswith('3.14.'),dependencies=rows,
                passed=python_version.startswith('3.14.') and all(r['matched'] for r in rows.values()),
                scope='Pinned supported-model environment; not clean-OS or hardware validation')

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);a=p.parse_args()
    if a.output and a.output.exists():p.error('Refusing overwrite')
    raw=LOCK.read_bytes();r=inspect(pins(raw.decode()))
    r.update(executable=sys.executable,platform=platform.platform(),lock_sha256=hashlib.sha256(raw).hexdigest())
    if r['passed']:
        try:
            import numpy
            import scipy.linalg
            import matplotlib
            import numba
            r['import_smoke_passed']=True
        except Exception as ex:r['passed']=False;r['import_smoke_passed']=False;r['import_error']=str(ex)
    else:r['import_smoke_passed']=False
    if a.output:
        a.output.mkdir(parents=True);(a.output/'environment.json').write_text(json.dumps(r,indent=2,allow_nan=False))
    print(json.dumps(r,indent=2));return 0 if r['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
