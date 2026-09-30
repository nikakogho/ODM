"""Exact, pinned validation-only extension of the admitted mesh sizes.

No arbitrary stale source allowed. Old force, energy and derivative code must
remain byte-equivalent after ONLY the listed input-limit replacements.
"""
import hashlib,subprocess
from pathlib import Path

REV='1f05d4bc4a87f543e9f3ef699c78e708282df338'
ROOT=Path(__file__).resolve().parents[1]
REPLACEMENTS={
    'experiments/variational_winding.py':(('1<=self.cells<=64','1<=self.cells<=256'),),
    'scripts/n09_mesh_contract.py':(('len(self.offsets_m)<=65','len(self.offsets_m)<=257'),('1<=cells<=64','1<=cells<=256'),('local_cells+free_cells>64','local_cells+free_cells>256')),
    'scripts/n09_direct_package.py':(('contact_cells not in (8,16,32,48)','contact_cells not in (8,16,32,48,64,128)'),('1<=free_cells<=40','1<=free_cells<=128'),('4+contact_cells+free_cells>64','4+contact_cells+free_cells>256'))
}


def verify_text(relative,original,current):
    if relative not in REPLACEMENTS:return False
    expected=original.replace('\r\n','\n')
    for before,after in REPLACEMENTS[relative]:
        if expected.count(before)!=1:return False
        expected=expected.replace(before,after)
    return current.replace('\r\n','\n')==expected


def accepts(path,old_hash):
    p=Path(path).resolve()
    try:relative=p.relative_to(ROOT).as_posix()
    except ValueError:return False
    if relative not in REPLACEMENTS:return False
    raw=subprocess.run(['git','show',REV+':'+relative],cwd=ROOT,check=True,capture_output=True).stdout
    # Git stores LF while the checkout source manifests may hash CRLF.
    forms=(raw,raw.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
    return old_hash in [hashlib.sha256(b).hexdigest() for b in forms] and verify_text(relative,raw.decode(),p.read_text(encoding='utf-8'))
