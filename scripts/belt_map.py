"""Locate body crossings by waist triangle, without saving motion frames."""
from pathlib import Path
from scripts import shoulder_map

EXTRA = ('desk/shoulder-shape.js', 'project/shoulder-joint.json', 'project/rim-grid.json',
         'scripts/belt_map.py')

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), EXTRA)
