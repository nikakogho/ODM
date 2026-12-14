"""Screen the selected shoulder change in full-body drawings at two resolutions."""
from pathlib import Path
from scripts import shoulder_map

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), ('desk/shoulder-shape.js',
                     'project/shoulder-shape.json', 'project/width-check.json', 'scripts/shoulder_joint.py',
                     'scripts/waist_rims.js', 'scripts/waist_ring.js', 'desk/rig-joins.js',
                     'desk/waist-ring.js', 'scripts/panel_spacing.js', 'desk/panel-spacing.js'))
