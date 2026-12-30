"""Offline checks for the test conditions, result counts and policy exports."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'experiments'), str(ROOT / 'methods')]
import analyze
import check as actors


def verify():
    if not __debug__:
        raise RuntimeError('Run Python with assertions enabled')
    actors.check()
    assert analyze.analyze() == json.loads((ROOT/'experiments/summary.json').read_text(encoding='utf8'))
    print('Verified 1024 conditions, 6144 results and three trained policies.')


if __name__ == '__main__':
    verify()
