"""Derive source-bound mass properties from an explicit component input file."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import component_layout_inputs as inputs
from scripts.run_selected_regression import sources


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists(): p.error('Fresh output required')
    def snapshot():
        return {**sources(), str(a.input.resolve()): hashlib.sha256(a.input.read_bytes()).hexdigest()}
    before = snapshot()
    result, doc = inputs.parse(a.input.read_bytes())
    report = dict(audit_completed=before == snapshot(), source_manifest=before,
                  input_document=doc, aggregate=asdict(result['aggregate']),
                  envelope_screen=result['envelope_screen'], scope=result['scope'])
    a.output.mkdir(parents=True)
    (a.output/'summary.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    print({key: value for key, value in report.items() if key not in ('input_document', 'source_manifest')})
    if not report['audit_completed']: raise SystemExit(1)
