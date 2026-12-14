"""Replay three front-arc alternatives against the paired shoulder map."""
from pathlib import Path
from scripts import shoulder_map

EXTRA = ('desk/shoulder-shape.js', 'project/shoulder-map.json', 'scripts/shoulder_shape.py')

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), EXTRA)
