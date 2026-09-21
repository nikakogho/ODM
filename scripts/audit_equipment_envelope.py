"""Read a receiver design and screen an explicitly illustrative package envelope."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import mass_properties as mass, receiver_design_inputs as inputs
from scripts.run_selected_regression import sources


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--design', type=Path, required=True)
    p.add_argument('--dimensions', type=float, nargs=3, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists(): p.error('Fresh output required')
    snapshot = {**sources(), str(a.design.resolve()): hashlib.sha256(a.design.read_bytes()).hexdigest()}
    model, _ = inputs.parse(a.design.read_bytes())
    dry = model.base.drive.mechanical.carrier
    component = mass.Component(dry.dry_mass, (0., 0., 0.), np.diag(dry.dry_inertia))
    screen = mass.box_screen(component, a.dimensions)
    final = {**sources(), str(a.design.resolve()): hashlib.sha256(a.design.read_bytes()).hexdigest()}
    report = dict(audit_completed=snapshot == final, sources_unchanged=snapshot == final,
                  source_manifest=snapshot, dry_mass_kg=dry.dry_mass, dry_inertia_kg_m2=list(dry.dry_inertia),
                  illustrative_full_dimensions_m=a.dimensions, screen=screen,
                  scope='Dry equipment COM tensor only. Envelope is a stated illustrative assumption, not measured or selected hardware. No saved simulation state changed. Additional rotor and rope contributions are excluded, not fitted away.')
    a.output.mkdir(parents=True)
    (a.output/'summary.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    print({k:v for k,v in report.items() if k != 'source_manifest'})
    if not report['audit_completed']: raise SystemExit(1)
