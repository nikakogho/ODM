"""Screen contacts with the rest of the curved-belt drawing for both shoulder controls and alternatives."""
from pathlib import Path
from scripts import belt_joint, shoulder_map

EXTRA = (*belt_joint.EXTRA, 'project/belt-joint.json', 'scripts/current_survey.js', 'scripts/front_joint.py',
         'scripts/shoulder_front.js', 'desk/shoulder-front.js', 'scripts/shoulder_shape.js',
         'project/shoulder-shape.json', 'project/shoulder-fine.json')

if __name__ == '__main__':
    shoulder_map.run(Path(__file__).with_suffix('.js'), EXTRA)
