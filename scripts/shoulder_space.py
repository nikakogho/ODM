"""Check both strips against all panels and inspect torso-fixed gaps independently."""
from pathlib import Path
from scripts import shoulder_map

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), ('desk/shoulder-shape.js',
                     'desk/rig-joins.js', 'project/shoulder-map.json', 'scripts/shoulder_space.py'))
