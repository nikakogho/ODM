"""Exact current-source replay, permitting explicit source-bound wrappers."""
import hashlib
from pathlib import Path


def current_manifest(recorded, required, root):
    root = Path(root).resolve()
    def normalized(manifest):
        output = {}
        for name, digest in manifest.items():
            p = Path(name); p = (p if p.is_absolute() else root/p).resolve()
            if not p.is_relative_to(root) or p in output or not p.is_file():
                raise ValueError('Unique repository-owned replay sources required')
            if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                raise ValueError('Exact current replay source required: '+name)
            output[p] = digest
        return output
    got, needed = normalized(recorded), normalized(required)
    if not needed or any(got.get(p) != digest for p,digest in needed.items()):
        raise ValueError('Every core/controller replay dependency required')
    return True


def settings(document, checkpoint):
    for key, default in (('mechanical_jacobian', 'finite'), ('inactive_batch_s', .01)):
        if document.get(key, default) != checkpoint.get(key, default):
            raise ValueError('Exact saved numerical settings required: '+key)
    jac = checkpoint.get('mechanical_jacobian', 'finite')
    if jac not in ('finite', 'fixed-bank') or checkpoint.get('inactive_batch_s', .01) != .01:
        raise ValueError('Qualified replay numerical settings required')
    return jac
