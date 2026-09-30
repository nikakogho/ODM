"""Narrow historical controller handoff, never a physical-source waiver.

A completed, passing parent may be followed by a revised controller. Its old
history remains attributed to its original generator; no receipt is rewritten.
The physical restart envelope must still pass the core's strict source check.
"""
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
GENERATORS={
    'scripts/continue_n10_service_cycle.py':{
        '67b8c6ecf6903feb738c3ced821474319173bf953ae0868368436a2db942902b':'9704137',
    },
}


def verify(manifest,root=ROOT):
    accepted=[];root=root.resolve()
    for name,digest in manifest.items():
        path=Path(name);path=(path if path.is_absolute() else root/path).resolve()
        if not path.is_relative_to(root) or not path.is_file():raise ValueError('Repository-owned existing checkpoint sources required')
        current=hashlib.sha256(path.read_bytes()).hexdigest()
        if current==digest:continue
        relative=path.relative_to(root).as_posix();revision=GENERATORS.get(relative,{}).get(digest)
        if revision is None:raise ValueError('Unapproved parent source change: '+relative)
        accepted.append(dict(path=relative,parent_sha256=digest,current_sha256=current,archived_revision=revision,
            scope='Historical completed controller only; physical restart sources remain exact'))
    return accepted
