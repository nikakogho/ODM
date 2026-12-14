"""Check the lower belt curve against the previous full-body geometry."""
from pathlib import Path
from scripts import belt_curve, shoulder_map

EXTRA = (*belt_curve.EXTRA, 'scripts/belt_curve.js', 'project/belt-curve.json', 'scripts/belt_joint.py',
         'scripts/waist_rims.js', 'scripts/waist_ring.js', 'desk/rig-joins.js', 'desk/waist-ring.js',
         'scripts/panel_spacing.js', 'desk/panel-spacing.js', 'desk/fixed.js', 'desk/carried.js',
         'desk/rig-bands.js', 'scripts/rig_bands.js')

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), EXTRA)
