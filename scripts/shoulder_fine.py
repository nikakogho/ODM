"""Compare shoulder arches with twice as many samples around each body ring."""
from pathlib import Path
from scripts import shoulder_map, shoulder_shape

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), (*shoulder_shape.EXTRA,
                     'scripts/shoulder_shape.js', 'scripts/shoulder_fine.py', 'project/width-check.json'))
