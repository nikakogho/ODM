"""Test a symmetric local change to the lower edge while keeping all hip endpoints fixed."""
from pathlib import Path
from scripts import belt_map, shoulder_map

EXTRA = (*belt_map.EXTRA, 'desk/belt-curve.js', 'scripts/belt_map.js', 'scripts/belt_curve.py',
         'project/belt-map.json')

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), EXTRA)
