"""Second lower-ceiling comparison using the same unoccupied interruption."""
import argparse
from pathlib import Path
from unittest.mock import patch

from scripts import small_stop_cases as study

LIMIT = 20.


def generate(original,folder):
    with patch.object(study,'LIMIT',LIMIT):
        study.generate(original,folder)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('original','folder'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
