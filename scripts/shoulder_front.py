"""Screen lower-front shoulder curves against the original two wrist and three width assumptions."""
from pathlib import Path
from scripts import shoulder_map, shoulder_shape

EXTRA = (*shoulder_shape.EXTRA, 'scripts/shoulder_shape.js', 'scripts/shoulder_front.py',
         'project/shoulder-shape.json', 'project/shoulder-fine.json', 'desk/shoulder-front.js',
         'desk/rig-bands.js', 'desk/carried.js', 'desk/fixed.js')

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), EXTRA)
